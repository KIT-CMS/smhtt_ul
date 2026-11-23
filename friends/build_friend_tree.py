#!/usr/bin/env python3
"""Build xsec friend trees for CROWN nanoAOD ntuples (consumed as xsec friends by shape production).

For every MC ntuple ``<base>/<era>/<nick>/<channel>/<file>.root`` a sibling friend
tree is written to ``<output>/<era>/<nick>/<channel>/`` with three constant branches:
``numberGeneratedEventsWeight`` (1/nevents), ``crossSectionPerEventWeight`` (xsec) and
``negative_events_fraction`` (generator_weight). Data/embedding samples are skipped;
ntuples without an ``ntuple`` tree get an empty friend tree so downstream file matching stays
consistent. Friend trees that already exist are not rebuilt, so a failed run can simply be rerun.

CLI:
    python3 friends/build_friend_tree.py --basepath <ntuples> --outputpath <friends> \
        --nthreads 20 --dataset-config datasets/datasets.json [--tempdir <dir>] [--debug]
API:
    from friends.build_friend_tree import main, collect_ntuples, parse_filepath
    main(["--basepath", ...])   # same as CLI; returns exit code
"""

import argparse
import glob
import json
import logging
import os
import shutil
import subprocess
import tempfile
from multiprocessing import Pool, RLock
from typing import Any

import ROOT
import XRootD.client.glob_funcs as xrdglob
from tqdm import tqdm
from XRootD import client
from XRootD.client.flags import DirListFlags

logger = logging.getLogger(__name__)

# (inputfile, workdir, output_path, dataset_proc, era, channel)
JobArgs = tuple[str, str, str, dict[str, Any], str, str]


def args_parser(argv: list[str] | None = None) -> argparse.Namespace:
    """Parse CLI arguments; pass ``argv`` when called as a library."""
    p = argparse.ArgumentParser(description="Generate xsec friend trees for SM-HTT analysis")
    p.add_argument("--basepath", type=str, required=True, help="Basepath")
    p.add_argument("--outputpath", type=str, required=True, help="Path to output directory")
    p.add_argument("--nthreads", type=int, default=1, help="Number of threads to use")
    p.add_argument("--dataset-config", type=str, default="datasets/datasets.json", help="path to the datasets.json")
    p.add_argument("--debug", action="store_true", help="enable debug logging (per-file trace)")
    p.add_argument("--tempdir", type=str, default=None,
                   help="Parent of the scratch directory for the friend trees before upload (default: system temp)")
    return p.parse_args(argv)


def parse_filepath(path: str) -> tuple[str, str, str]:
    """
    Split an ntuple path; expects ``/<base>/<era>/<nick>/<channel>/<file>.root``.

    Returns ``(era, nick, channel)`` in path order.
    """
    splitted = path.split("/")
    return splitted[-4], splitted[-3], splitted[-2]


def collect_ntuples(base_path: str) -> list[str]:
    """Glob ``<base_path>/*/*/*/*.root``, over xrootd when base_path starts with root://."""
    if base_path.startswith("root://"):
        return xrdglob.glob(base_path)
    return glob.glob(base_path)


def check_file_exists_remote(serverpath: str, file_path: str) -> bool:
    """Return True if ``file_path`` exists (locally, or on the xrootd server behind ``serverpath``)."""
    if not serverpath.startswith("root://"):
        # local output path (ceph or plain dir): the store/ceph string parsing crashed here
        return os.path.exists(file_path)
    server_url = serverpath.split("store")[0][:-1]
    file_path = "/store" + serverpath.split("store")[1] + file_path.replace(serverpath, "")
    myclient = client.FileSystem(server_url)
    status, _ = myclient.stat(file_path, DirListFlags.STAT)
    return status.ok


def job_wrapper(args: JobArgs) -> bool:
    """Pool needs a single-argument callable; catching here keeps one bad ntuple from aborting the run."""
    try:
        friend_producer(*args)
        return True
    except Exception as error:  # deliberately broad: a failed job must not kill the pool
        logger.error(f"job failed: {args[0]} ({type(error).__name__}: {error})")
        return False


def friend_producer(
    inputfile: str,
    workdir: str,
    output_path: str,
    dataset_proc: dict[str, Any],
    era: str,
    channel: str,
) -> None:
    """Build the friend tree for one ntuple (or an empty one if it is empty/broken)."""
    temp_output_file = os.path.join(workdir, era, dataset_proc["nick"], channel, os.path.basename(inputfile))
    final_output_file = os.path.join(output_path, era, dataset_proc["nick"], channel, os.path.basename(inputfile))
    logger.debug(f"Processing {inputfile}")
    logger.debug(f"Outputting to {temp_output_file}")
    if check_file_exists_remote(output_path, final_output_file):
        return
    os.makedirs(os.path.dirname(temp_output_file), exist_ok=True)
    if is_file_empty(inputfile):
        logger.warning(f"{inputfile} is empty, generating empty friend tree")
        generate_empty_friend_tree(temp_output_file)
    else:
        build_rdf(inputfile, dataset_proc, temp_output_file)
    upload_file(output_path, temp_output_file, final_output_file)


def is_file_empty(inputfile: str) -> bool:
    """True if the file has no ``ntuple`` tree. Raises OSError if the file cannot be opened.

    An unopenable file must not get an empty friend tree: over xrootd that is often a transient
    error, and the empty friend would then be kept forever because existing friends are skipped.
    """
    try:
        rootfile = ROOT.TFile.Open(inputfile, "READ")
    except OSError:
        rootfile = None
    if not rootfile or rootfile.IsZombie():
        raise OSError(f"cannot open {inputfile}")
    if "ntuple" not in [x.GetTitle() for x in rootfile.GetListOfKeys()]:
        logger.warning(f"{inputfile} is empty")
        logger.debug(f"Available keys: {[x.GetTitle() for x in rootfile.GetListOfKeys()]}")
        rootfile.Close()
        return True
    rootfile.Close()
    return False


def build_rdf(inputfile: str, dataset_proc: dict[str, Any], output_file: str) -> None:
    """Copy the three constant weight branches from ``dataset_proc`` into a friend tree."""
    rootfile = ROOT.TFile.Open(inputfile, "READ")
    rdf = ROOT.RDataFrame("ntuple", rootfile)
    numberGeneratedEventsWeight = 1 / float(dataset_proc["nevents"])
    crossSectionPerEventWeight = float(dataset_proc["xsec"])
    negative_events_fraction = float(dataset_proc["generator_weight"])
    rdf = rdf.Define(
        "numberGeneratedEventsWeight",
        "(float){ngw}".format(ngw=numberGeneratedEventsWeight),
    )
    rdf = rdf.Define(
        "crossSectionPerEventWeight",
        "(float){xsec}".format(xsec=crossSectionPerEventWeight),
    )
    rdf = rdf.Define(
        "negative_events_fraction",
        "(float){negative_events_fraction}".format(negative_events_fraction=negative_events_fraction),
    )
    rdf.Snapshot(
        "ntuple",
        output_file,
        [
            "numberGeneratedEventsWeight",
            "crossSectionPerEventWeight",
            "negative_events_fraction",
        ],
    )
    rootfile.Close()


def upload_file(redirector: str, input_file: str, output_file: str, max_retries: int = 5) -> None:
    """Move the temp friend tree to its final destination (xrdcp with retries for remote).

    Raises RuntimeError after ``max_retries`` failed attempts, so a failed upload counts
    as a failed job instead of silently leaving the friend tree missing.
    """
    for attempt in range(1, max_retries + 1):
        if output_file.startswith("root://"):
            # -f: a failed attempt can leave a partial file that would block the retry
            proc = subprocess.run(["xrdcp", "-f", input_file, output_file], check=False)
            if proc.returncode == 0 and check_file_exists_remote(redirector, output_file):
                return
        else:
            os.makedirs(os.path.dirname(output_file), exist_ok=True)
            shutil.move(input_file, output_file)
            return
        logger.warning(f"Failed to upload {output_file} (attempt {attempt}/{max_retries})")
    raise RuntimeError(f"upload of {output_file} failed after {max_retries} attempts")


def generate_empty_friend_tree(output_file: str) -> None:
    """Write a friend tree with no branches, so downstream file matching stays consistent."""
    friend_tree = ROOT.TFile(output_file, "RECREATE")
    tree = ROOT.TTree("ntuple", "")
    tree.Write()
    friend_tree.Close()


def main(argv: list[str] | None = None) -> int:
    """Run the full pipeline; returns exit code (0 on success, 1 if any ntuple failed).

    ``argv`` defaults to sys.argv[1:], so this works both from the CLI and as
    ``main(["--basepath", ...])`` from an importing script. ``--debug`` switches
    logging to DEBUG; basicConfig is a no-op if the importing script already
    configured logging.
    """
    args = args_parser(argv)
    logging.basicConfig(
        level=logging.DEBUG if args.debug else logging.INFO,
        format="%(asctime)s %(levelname)s %(message)s",
        datefmt="%H:%M:%S",
    )
    with open(args.dataset_config, "r") as f:
        dataset = json.load(f)

    base_path = os.path.join(args.basepath, "*/*/*/*.root")
    logger.info(f"Collecting ntuples from {base_path}")
    ntuples = collect_ntuples(base_path)
    if not ntuples:
        # an empty glob usually means a wrong basepath or ntuple tag
        logger.error(f"no ntuples found under {base_path}")
        return 1
    logger.info(f"Found {len(ntuples)} ntuples")

    failed = 0
    jobs: list[tuple[str, str, str, str]] = []  # (ntuple, nick, era, channel)
    for ntuple in ntuples:
        era, nick, channel = parse_filepath(ntuple)
        if nick not in dataset:
            logger.error(f"{nick} is not in {args.dataset_config}, skipped: {ntuple}")
            failed += 1
        elif dataset[nick]["sample_type"] not in ("data", "embedding"):  # data/embedding need no xsec friends
            jobs.append((ntuple, nick, era, channel))
    if not jobs:
        logger.info("No simulated samples, nothing to do")
        return 1 if failed else 0

    nthreads = min(args.nthreads, len(jobs))
    logger.info(f"Building friend trees for {len(jobs)} ntuples with {nthreads} processes")
    # a fresh directory, so the cleanup below can never delete files that were there before
    workdir = tempfile.mkdtemp(prefix="xsec_friends_", dir=args.tempdir)
    try:
        arguments: list[JobArgs] = [(ntuple, workdir, args.outputpath, dataset[nick], era, channel) for ntuple, nick, era, channel in jobs]
        with tqdm(total=len(arguments), desc="Total progress", position=nthreads + 1, dynamic_ncols=True, leave=True) as pbar, \
                Pool(nthreads, initargs=(RLock(),), initializer=tqdm.set_lock) as pool:
            for ok in pool.imap_unordered(job_wrapper, arguments):
                failed += not ok
                pbar.update(1)
    finally:
        shutil.rmtree(workdir, ignore_errors=True)
    if failed:
        logger.error(f"{failed} friend trees failed or were skipped; rerun to retry them (existing friends are kept)")
    return 1 if failed else 0

if __name__ == "__main__":
    import sys

    sys.exit(main())

# Embedding tau ID + ES scale factors (`smhtt_ul`, branch `tauID_SFs_dev_run3_CW_SK`)

This repository measures **tau identification (ID) scale factors** and **tau energy scale (ES) corrections** for
DeepTau2018v2p5 using **τ-embedded Z/γ\*→ττ events** in the μτ<sub>h</sub> (`mt`) channel. The dimuon channel (`mm`)
serves as a muon control region that constrains the embedded-sample normalisation.

For each tau category (decay mode, optionally split in pT), one simultaneous fit extracts two parameters of interest (POIs):

| POI | Meaning |
|---|---|
| `r_EMB_{cat}` | tau ID scale factor (normalisation of the embedded signal) |
| `ES_{cat}` | tau energy scale shift in % (template morphing between ES-shifted embedded shapes) |

The deliverable is a [correctionlib](https://github.com/cms-nanoAOD/correctionlib) JSON in `Tau_SFs_DT2p5/`.

> Era: Run3 2024C (era string `2024`). The stages up to `plot-shapes` and `sync` have been run and checked on 2024C.
> The fit stages (`datacard` …) were ported from the old bash driver but **have not run on Run3 yet**; see
> [Status and known issues](#7-status-and-known-issues).

---

## Contents

1. [Setup](#1-setup)
2. [Configuration and driver](#2-configuration-and-driver)
3. [Workflow overview](#3-workflow-overview)
4. [How names evolve through the chain](#4-how-names-evolve-through-the-chain)
5. [Step by step](#5-step-by-step)
6. [Output layout](#6-output-layout)
7. [Status and known issues](#7-status-and-known-issues)

---

## 1. Setup

```bash
git clone git@github.com:KIT-CMS/smhtt_ul.git -b tauID_SFs_dev_run3_CW_SK
cd smhtt_ul
git submodule update --init --recursive        # ntuple_processor, Dumbledraw, datasets
voms-proxy-init --voms cms --valid 192:00       # ntuples and friends are read via xrootd from dCache
bash utils/install_combine_tauid.sh             # once, only for the fit stages (CMSSW_16_0_0 + combine)
```

**No environment has to be sourced.** The driver runs with the system `python3` (3.9+, needs PyYAML) and starts every
command in the environment it needs:

| Environment | Setup script (sourced by the driver) | Used by |
|---|---|---|
| LCG_108 (python3 + ROOT) | `utils/setup_root.sh` | all stages up to `sync`, plots, `corrlib` |
| CMSSW_16_0_0 + combine v11.1.0 + CombineHarvester v4.0.0 + TauIDSFMeasurement `tauid_run3_py` (`morphing_tauid.py`) | `utils/setup_cmssw_tauid.sh` | `datacard` … `impacts` |

For condor jobs the grid proxy must be on a shared file system: `$X509_USER_PROXY`, or by default
`~/.globus/x509up` (`voms-proxy-init --voms cms --out ~/.globus/x509up`).

---

## 2. Configuration and driver

A measurement is described by **one YAML file** in `configs/`. Every path is derived from it in
`tau_id_es_measurement/pipeline/config.py`, so nothing has to be repeated on the command line.
`configs/2024C_fourth_try.yaml` is the same measurement on the ntuples rebuilt with the muon and embedding-selection
weight uncertainties (`*_rebuilt_uncertainties`); it needs its own `binning` run first.

```yaml
# configs/2024C_third_try.yaml (excerpt)
era: "2024"
tag: Third_try_Run3_2024C            # names shapes, datacards, fits and plots
bin_tag: Third_try_Run3_2024C        # config/gof_binning/binning_2024_mt_<bin_tag>.yaml
ntupletag: {mt: tauid_2024C_mt_all_revised_v3, mm: tauid_2024C_mm_all_revised_v3}
storage: {ntuple_user: skaiser, friends_user: skaiser}   # omit to use your own dCache area
output_dir: ""                                            # output/, log/, combine_logs/ (empty = repo)
wp: {vsjet: Tight, vsele: VVLoose, vsmu: Tight}
es: {down: -20.0, up: 20.0, step: 1.0}                    # tau ES scan points in % (mt only)
categories: [DM0, DM1, DM1011, DM0_PT20_40, …]            # fit categories
plot_categories: [Inclusive]                              # plotted only (all decay modes)
cmssw: CMSSW_16_0_0
corrlib: {vsjet: [Tight], vsele: [VVLoose], tags: [Third_try_Run3_2024C]}
```

The driver is **`tauid.py`**. Each call runs one stage:

```bash
python3 tauid.py <stage> -c configs/2024C_third_try.yaml [options]
python3 tauid.py --help
```

| Option | Meaning |
|---|---|
| `--channels mt,mm` | shape stages: channels to process (default both) |
| `--categories DM0,DM1` | fit stages: categories (default: all of the config) |
| `--dry-run` | print every command instead of running it |
| `--jobs N` | fit stages: categories in parallel (default: cores / threads per category) |
| `--fail-fast` | fit stages: stop all categories after the first failure |
| `--processes`, `--threads` | `shapes`: processes and threads of the event loop (default 6 × 12) |
| `--graph N` | `condor-rerun`: graph number or range (`17`, `20-29`) |
| `--es-family` | `plot-shapes`: overlay four ES-shifted embedded templates |

**Parallel categories.** The fit stages run one task per category. Each task writes its own log
`log/<stage>/<tag>/<category>.log`; the terminal shows `[3/9] DM1 done (4m12s)` lines and a summary table at the end.
A failing category does not stop the others (unless `--fail-fast` is set), but the exit code is non-zero. Ctrl-C stops
pending tasks and terminates running `combine` processes.

**Code layout.**

| Path | Content |
|---|---|
| `tauid.py` | command line |
| `tau_id_es_measurement/pipeline/config.py` | config loading and **all output paths** |
| `tau_id_es_measurement/pipeline/env.py` | runs commands in the LCG or CMSSW environment |
| `tau_id_es_measurement/pipeline/parallel.py` | parallel per-category tasks, logs, summary |
| `tau_id_es_measurement/pipeline/shapes.py` | `xsec` … `sync` |
| `tau_id_es_measurement/pipeline/combine.py`, `fit.py` | `datacard` … `impacts` |
| `tau_id_es_measurement/pipeline/corrlib.py` | `corrlib` |
| `shapes/produce_shapes_tauid_es.py` | booking of all histograms (uses `config/shapes/*`) |
| `shapes/es_shifts.py` | ES scan points and sample names (`-2.0` → `embminus2p0`), shared by all steps |

---

## 3. Workflow overview

Solid arrows show data flow, labelled with the artefact. Dashed arrows are hidden couplings: a later stage reads a file
that an earlier stage wrote.

```mermaid
flowchart TD
    subgraph IN["Inputs (dCache, xrootd)"]
        NT[("CROWN ntuples<br/>ntupletag/CROWNRun")]
        DB[("datasets.json<br/>xsec, nevents, genweight")]
    end

    subgraph PREP["Preparation · LCG"]
        XSEC["xsec<br/>friends/build_friend_tree.py"]
        BIN["binning<br/>gof/build_binning.py"]
    end

    subgraph SHAPES["Shapes · LCG"]
        LOCAL["shapes<br/>local event loop + estimate"]
        CSUB["condor-submit<br/>one job per graph"]
        CRERUN["condor-rerun"]
        CMERGE["condor-merge<br/>hadd + estimate"]
        PLOT["plot-shapes"]
        SYNC["sync<br/>combine input format"]
    end

    subgraph MODEL["Statistical model · CMSSW"]
        DC["datacard<br/>morphing_tauid.py"]
        WS["workspace<br/>text2workspace"]
        SCAN["scan<br/>full + closeup scans"]
    end

    subgraph FITS["Fit and validation · CMSSW"]
        FIT["fit"]
        PF["postfit"]
        PPF["plot-postfit"]
        GOF["gof"]
        IMP["impacts"]
        CORR["correlation"]
    end

    subgraph OUT["Deliverable"]
        CL["corrlib"]
        JSON[("Tau_SFs_DT2p5/<br/>DeepTau2018v2p5_id_es_embedding2024.json")]
    end

    NT --> XSEC
    DB --> XSEC
    XSEC -- "xsec friends" --> BIN
    BIN -- "binning_2024_mt_{bin_tag}.yaml" --> LOCAL
    BIN --> CSUB
    CSUB -- "job outputs *.root" --> CMERGE
    CRERUN -.-> CMERGE
    LOCAL -- "m_vis.root" --> SYNC
    CMERGE -- "m_vis.root" --> SYNC
    LOCAL --> PLOT
    SYNC -- "htt_{ch}.inputs-sm-Run2024-TauID_ES.root" --> DC
    DC -- "htt_mt_{cat}/*.txt" --> WS
    WS -- "workspace_{cat}_{tag}_multidimfit.root" --> SCAN
    SCAN -. "1D_closeup_scan_*.yaml<br/>(fit window + start)" .-> FIT
    SCAN -.-> GOF
    SCAN -.-> IMP
    WS --> FIT
    FIT -- "multidimfit.*.root" --> PF
    FIT --> CORR
    PF --> PPF
    FIT -. "higgsCombine.comb_sep_fit_*.root" .-> CL
    CL --> JSON
```

**Shortest path to the deliverable:**

```bash
C=configs/2024C_third_try.yaml
python3 tauid.py xsec     -c $C     # skips friends that already exist
python3 tauid.py binning  -c $C
python3 tauid.py shapes   -c $C     # or condor-submit, then condor-merge
python3 tauid.py sync     -c $C
python3 tauid.py datacard -c $C
python3 tauid.py workspace -c $C
python3 tauid.py scan     -c $C
python3 tauid.py fit      -c $C
python3 tauid.py corrlib  -c $C
```

---

## 4. How names evolve through the chain

Each stage finds its inputs **by name**. The tables follow one ES point and one category through the chain, for the
config above and category `DM0`.

```mermaid
flowchart LR
    A["ES value<br/>-2.0 %"] --> B["sample name<br/>embminus2p0"]
    B --> C["shapes key<br/>embminus2p0#mt-Embedded-DM0#Nominal#m_vis"]
    C --> D["synced histogram<br/>mt_DM0/EMB_DM0_-2.0"]
    D --> E["datacard process<br/>EMB_DM0 (morphed in ES)"]
    E --> F["POIs<br/>r_EMB_DM0, ES_DM0"]
    F --> G["fit result<br/>higgsCombine.comb_sep_fit_TAG_DM0..."]
    G --> H["correctionlib<br/>DeepTau2018v2p5VSjet / tau_energy_scale"]
```

| Stage | Where the name is made | Example |
|---|---|---|
| ES value → sample name | `shapes/es_shifts.py` | `-2.0` → `embminus2p0`; `2.0` → `emb2p0`; `0.0` → nominal `EMB` |
| ES value → CROWN branch | `shapes/utils.py` | `m_vis` → `m_vis__EMBtauESshift_minus2p0` |
| Shapes histogram key | `ntuple_processor`: `dataset#selections#variation#variable` | see 4.1 |
| QCD estimate | `shapes/estimations/qcd.py` | `data#mt-DM0#same_sign#m_vis` → `QCD#mt-QCD-DM0#Nominal#m_vis` |
| Embedded tt̄ variation | `shapes/estimations/ttbar_emb.py` | `EMB#mt-Embedded-DM0#CMS_emb_ttbar_contamination_EraDown#m_vis` |
| Synced histogram | `shapes/convert_to_synced_shapes.py` | `mt_DM0/EMB_DM0_-2.0`, `mt_DM0/EMB_DM0_0.0`, `mt_DM0/ZL`, `mt_DM0/data_obs` |
| Systematic suffix | `convert_to_synced_shapes.py` (`Era` → `Run2024`) | `EMB_DM0_0.0_CMS_emb_ttbar_contamination_Run2024Down` |
| mm control region | `convert_to_synced_shapes.py` | `mm_control_region/MUEMB` |
| Datacard rate parameter | `pipeline/fit.py` | `r_DY_incl_DM0 rateParam * EMB_DM0 1.0 [0.5,1.5]` (also `ZL`, `ZJ`, `MUEMB`) |
| POIs | `workspace` (`map=^.*/EMB_DM0:r_EMB_DM0[1,0.1,2.9]`) + ES morphing | `r_EMB_DM0`, `ES_DM0` |
| Fit result | `fit` | `higgsCombine.comb_sep_fit_<tag>_DM0.MultiDimFit.mH125.root` |
| Deliverable | `friends/create_correctionlib.py` | `Tau_SFs_DT2p5/DeepTau2018v2p5_id_es_embedding2024.json` |

### 4.1 Histogram keys in the shapes file (`m_vis.root`)

Format: **`<dataset>#<channel>-<process selections>-<category>#<variation>#<variable>`**

| Key | Meaning |
|---|---|
| `data#mt-DM0#Nominal#m_vis` | data, opposite-sign signal region, DM0 (data has only channel + category) |
| `data#mt-DM0#same_sign#m_vis` | data, same-sign region (input of the QCD estimate) |
| `EMB#mt-Embedded-DM0#Nominal#m_vis` | nominal embedded sample |
| `embminus2p0#mt-Embedded-DM0#Nominal#m_vis` | embedded with the tau ES shifted by −2 % |
| `DY#mt-DY-ZL-DM0#Nominal#m_vis` | DY with a lepton faking τ<sub>h</sub> (`DY-ZTT`, `DY-ZJ`, `TT-TTT`, `VV-VVL`, `ST-STJ`, `W`, …) |
| `EMB#mt-Embedded-DM0#CMS_eff_m_id_systUp#m_vis` | systematic variation stored in the ntuples |
| `EMB#mm-Embedded-control_region#Nominal#m_vis` | mm control region |

### 4.2 Process names in the synced file

| Shapes key | Synced (`mt_DM0/…`) |
|---|---|
| `data#mt-DM0#Nominal` | `data_obs` |
| `EMB#mt-Embedded-DM0#Nominal` | `EMB_DM0_0.0` |
| `embminus2p0#mt-Embedded-DM0#Nominal` | `EMB_DM0_-2.0` |
| `DY#mt-DY-ZL-DM0#Nominal` | `ZL` (`DY-ZTT→ZTT`, `TT-TTL→TTL`, `VV-VVJ→VVJ`, …) |
| `QCD#mt-QCD-DM0#Nominal` | `QCD` (the `QCDMC` variant is not copied) |
| `…#<shift>Up` | `<process>_<shift>Up` |
| `EMB…#CMS_eff_m_id_stat_2024Up` (also `id_syst`, `iso_*`) | `EMB_DM0_0.0_CMS_eff_m_id_stat_emb_2024Up`: embedded muon ID/iso are decorrelated from MC |
| `…#same_sign`, `…#anti_iso` | not copied (only inputs of the estimates) |
| `EMB#mm-Embedded-control_region#Nominal` | `mm_control_region/MUEMB` |

### 4.3 Output paths

All paths come from `tau_id_es_measurement/pipeline/config.py`:

| Output | Path |
|---|---|
| shapes | `output/shapes/<ntupletag[ch]>/<era>-<tag>/<vsjet>/<vsele>/<ch>/m_vis.root` |
| synced shapes | `output/shapes_synced/<ntupletag[ch]>/<era>-<tag>/<vsjet>/<vsele>/<ch>/` |
| condor graphs + jobs | `output/condor_shapes/<era>-<ch>-<tag>.pkl` and `output/condor_shapes/<era>-<ch>-<tag>/` |
| datacards, workspaces, fit files | `output/datacards/<tag>/<era>/<vsjet>/<vsele>/htt_mt_<cat>/` |
| scan windows | `tau_id_es_measurement/confidence_yaml/1D_{full,closeup}_scan_<tag>_<cat>_contours.yaml` |
| plots | `output/plots/<tag>/{shapes,scans,postfits,corr,impacts,gof}/<vsjet>/<vsele>/`, `output/plots/<tag>/sfs/` |
| logs | `log/<stage>/<tag>/<cat>.log`, `combine_logs/` |

mt and mm have their own ntuple tag, so the shapes paths differ per channel. The datacard path has no ntuple tag
because one datacard combines both channels.

---

## 5. Step by step

Every step lists: **purpose · command · data flow · output structure**.

### 5.1 `xsec`: cross-section friend trees

**Purpose.** For every ntuple file, create a friend tree with the per-sample normalisation constants. The shape
producer combines them with the luminosity to normalise the simulated samples. Existing friends are skipped.

```mermaid
flowchart LR
    A[("CROWNRun ntuples<br/>era/nick/channel/*.root")] --> S["friends/build_friend_tree.py"]
    D[("datasets.json")] --> S
    S --> O[("CROWNFriends/xsec/<br/>era/nick/channel/*.root")]
```

**Output structure.** One file per ntuple, `<friends_dir>/<era>/<nick>/<channel>/<same basename>.root`:

```
<file>.root
└── TTree "ntuple"
    ├── numberGeneratedEventsWeight   float  = 1 / nevents
    ├── crossSectionPerEventWeight    float  = xsec  [pb]
    └── negative_events_fraction      float  = generator_weight
```

---

### 5.2 `binning`: data-driven m_vis binning

**Purpose.** m_vis bin edges per category from the deciles of the selected data, so that every bin is populated.

```mermaid
flowchart LR
    A[("ntuples + xsec friends")] --> S["gof/build_binning.py"]
    S --> O[("config/gof_binning/<br/>binning_2024_mt_Third_try_Run3_2024C.yaml")]
```

**Output structure** (excerpt of `config/gof_binning/binning_2024_mt_Second_try_Run3_2024C.yaml`):

```yaml
DM0:
  m_vis:
    bins: [30.05, 51.23, 56.36, 60.22, 63.82, 67.54, 71.71, 77.63, 88.94, 101.48, 159.69]
    cut: (m_vis>30.047516958618164)&&(m_vis<159.6902092529297)
    expression: m_vis
```

Categories without an entry (e.g. `Inclusive`) use 24 equal bins from 30 to 150 GeV
(`config/shapes/tauid_measurement_binning.py`). The shape producer stops if the binning file is missing.

---

### 5.3 `shapes` / `estimate`: histograms of all processes

**Purpose.** Book and fill the m_vis histograms of all processes, categories, ES shifts and systematic variations,
then add the data-driven estimates. `estimate` alone reruns only the estimates; it is safe to repeat.

```mermaid
flowchart LR
    A[("ntuples + friends")] --> P["shapes/produce_shapes_tauid_es.py"]
    B[("binning YAML")] --> P
    P --> R[("output/shapes/…/ch/m_vis.root")]
    R --> E["shapes/do_estimations.py<br/>QCD; mt: embedded tt contamination"]
    E --> R
```

What is booked (`shapes/produce_shapes_tauid_es.py`):

| Channel | Processes | Regions | Systematics |
|---|---|---|---|
| mt | data, EMB, ES-shifted EMB (`emb…`), ZTT/ZL/ZJ, TTT/TTL/TTJ, STT/STL/STJ, VVT/VVL/VVJ, W | opposite-sign, same-sign, anti-isolated | shifts stored in the ntuples, top-pT reweighting, jet→τ fake rate |
| mm | data, EMB, ZL, TTL, STL, VVL, W | opposite-sign, same-sign | shifts stored in the ntuples, top-pT reweighting |

**Output structure.** One flat file of `TH1D` per channel (keys as in 4.1). For mt with 1 % steps over ±20 % there are
40 shifted embedded templates per category, 14 categories (9 fit categories, DM10/DM11 split by pT, `Inclusive`), and
about 32 000 histograms in total.

The local event loop takes about 10 h for mt (6 processes × 12 threads); use condor for faster turnaround.

---

### 5.4 `condor-submit`, `condor-rerun`, `condor-merge`: shapes on HTCondor

**Purpose.** The same histograms as `shapes`, split into one HTCondor job per computation graph.

```mermaid
flowchart LR
    P["condor-submit<br/>produce_shapes_tauid_es.py --only-create-graphs"] --> G[("output/condor_shapes/2024-mt-TAG.pkl")]
    G --> A["submit/prepare_args_file.py<br/>+ 2 JDLs"]
    A --> J["condor jobs<br/>submit/single_graph_job.sh"]
    J --> O[("output/condor_shapes/2024-mt-TAG/*.root")]
    R["condor-rerun --graph N"] -.-> O
    O --> M["condor-merge<br/>hadd + estimate"]
    M --> S[("output/shapes/…/mt/m_vis.root")]
```

`condor-merge` refuses to merge while job outputs are missing and tells you which stage to rerun. Job logs go to
`log/condor/<era>-<ch>-<tag>/`.

---

### 5.5 `plot-shapes`: control plots

Stacked m_vis plots for every fit category and `Inclusive` (mt), and the control region (mm), written to
`output/plots/<tag>/shapes/<vsjet>/<vsele>/emb_classic_<cat>_m_vis.{png,pdf}`. With `--es-family`, four ES-shifted
embedded templates (−20 %, −10 %, +10 %, +20 %) are overlaid.

---

### 5.6 `sync`: combine input format

**Purpose.** Convert the shapes into one directory per `<channel>_<category>` with combine process names.

```mermaid
flowchart LR
    R[("output/shapes/…/ch/m_vis.root")] --> C["shapes/convert_to_synced_shapes.py"]
    C --> S1[("synced_shapes-DM0.root …")]
    S1 --> H["hadd"]
    H --> S2[("htt_mt.inputs-sm-Run2024-TauID_ES.root")]
```

**Output structure** (`output/shapes_synced/<ntupletag>/<era>-<tag>/<vsjet>/<vsele>/<ch>/`):

```
htt_mt.inputs-sm-Run2024-TauID_ES.root
├── mt_DM0/
│   ├── data_obs
│   ├── EMB_DM0_0.0                     ← nominal embedded
│   ├── EMB_DM0_-20.0 … EMB_DM0_20.0    ← ES templates
│   ├── EMB_DM0_0.0_CMS_emb_ttbar_contamination_Run2024Up / …Down
│   ├── QCD, ZL, ZJ, ZTT, TTL, TTJ, TTT, VVL, VVJ, VVT, STL, STJ, STT, W
│   └── <process>_<systematic>Up / Down
├── mt_DM1/ …
└── mt_Inclusive/

htt_mm.inputs-sm-Run2024-TauID_ES.root
└── mm_control_region/
    └── data_obs, MUEMB, ZL, TTL, VVL, STL, W, QCD, …
```

---

### 5.7 `datacard`: datacards per category

**Purpose.** `morphing_tauid.py` (TauIDSFMeasurement, CombineHarvester) reads the mt and mm synced files and writes one datacard set per
category. `EMB_{cat}` is a process whose shape is **morphed in `ES_{cat}`** between the `EMB_{cat}_<value>` templates.
The driver then appends one normalisation shared by the Z→ll-like processes of the category and the control region.

```
output/datacards/<tag>/<era>/<vsjet>/<vsele>/htt_mt_DM0/
├── htt_mt_*.txt     … r_DY_incl_DM0 rateParam * EMB_DM0 1.0 [0.5,1.5]   (+ ZL, ZJ)
├── htt_mm_*.txt     … r_DY_incl_DM0 rateParam * MUEMB   1.0 [0.5,1.5]
└── *.root           shapes referenced by the cards (layout defined by morphing_tauid.py)
```

Runs one category at a time by default (`--jobs` to change).

---

### 5.8 `workspace`

`combineTool.py -M T2W` per category with `multiSignalModel`, POI `r_EMB_<cat>` ∈ [0.1, 2.9] (plus `ES_<cat>` from
the morphing) → `htt_mt_<cat>/workspace_<cat>_<tag>_multidimfit.root`.

---

### 5.9 `scan`: likelihood scans, which define the fit window

**Purpose.** −2ΔlnL in the (`r_EMB`, `ES`) plane. A **full scan** over a wide window (`r_EMB` 0.11–2.89, `ES` ±19.9,
289 points in 2D, 17 in 1D) locates the minimum. A **closeup scan** then zooms into the 2σ window written by the
full scan. The closeup YAML is the **input of all later fits**.

```mermaid
flowchart LR
    W[("workspace")] --> F["MultiDimFit grid<br/>2D + 1D r_EMB + 1D ES"]
    F --> P1["plot_2D_scan.py"]
    P1 --> Y1[("1D_full_scan_TAG_DM0_contours.yaml")]
    Y1 -- "2σ window" --> F2["MultiDimFit grid (closeup)"]
    F2 --> P2["plot_2D_scan.py --closeup_scan"]
    P2 --> Y2[("1D_closeup_scan_TAG_DM0_contours.yaml")]
```

**Output structure.** Scan files in `htt_mt_<cat>/` (`higgsCombine.scan_2D_<cat>_<tag>…`,
`…2D_closeup_scan…`, `…1D_closeup_scan_rEMB…`, `…1D_closeup_scan_ES…`), each with a `limit` tree holding
`r_EMB_<cat>`, `ES_<cat>` and `deltaNLL` per grid point. YAML in `tau_id_es_measurement/confidence_yaml/`:

```yaml
Third_try_Run3_2024C:          # tag
  DM0:
    ID:   [low_1σ, up_1σ]      # r_EMB interval
    ID_2: [low_2σ, up_2σ]
    ES:   [low_1σ, up_1σ]
    ES_2: [low_2σ, up_2σ]
    fit:  {ID: …, ES: …}       # best-fit point
    scale_range: 0.05
```

Plots: `output/plots/<tag>/scans/<vsjet>/<vsele>/` (closeup) and `…/full/` (full scan).

---

### 5.10 `fit`: the measurement

`MultiDimFit --algo singles` inside the closeup 2σ window, starting at the scan minimum. It gives the central values
and ±1σ of `r_EMB_<cat>` and `ES_<cat>`.

```
htt_mt_<cat>/higgsCombine.comb_sep_fit_<tag>_<cat>.MultiDimFit.mH125.root
├── TTree "limit"    rows: best fit, then (down, up) per POI
├── TNamed "WP", "WP_VSe", "WP_VSmu"    ← read by the correction lib
└── RooWorkspace "w"
htt_mt_<cat>/multidimfit.comb_sep_fit_<tag>_<cat>.root
└── RooFitResult "fit_mdf"
```

---

### 5.11 Validation stages

| Stage | Does | Writes |
|---|---|---|
| `postfit` | `PostFitShapesFromWorkspace`, prefit and postfit (`fit_mdf`) | `htt_mt_<cat>/<tag>_singles-{prefit,postfit-s}.root` |
| `plot-postfit` | pre/postfit stack plots, mt category and mm control region | `output/plots/<tag>/postfits/<vsjet>/<vsele>/` |
| `correlation` | correlation of `r_EMB` and `ES` | `output/plots/<tag>/corr/<vsjet>/<vsele>/POIS_correlations_ID_ES_<cat>.{pdf,png}` |
| `gof` | saturated goodness of fit, data vs. 100 toys | `htt_mt_<cat>/gof_<cat>_<tag>.json`, `output/plots/<tag>/gof/<vsjet>/<vsele>/` |
| `impacts` | nuisance impacts on both POIs | `output/plots/<tag>/impacts/<vsjet>/<vsele>/tauid_impacts_<cat>{.json,_ID.pdf,_ES.pdf}` |

---

### 5.12 `corrlib`: the deliverable

Collects the `fit` results of every category × `corrlib.tags` × `corrlib.vsjet` × `corrlib.vsele` (missing ones are
listed and skipped) and writes the correctionlib JSON plus summary plots.

```
Tau_SFs_DT2p5/DeepTau2018v2p5_id_es_embedding2024.json
├── DeepTau2018v2p5VSjet          ID SF (r_EMB central / up / down) per DM [and pT] and WP pair
├── tau_energy_scale              ES per DM and pT
└── tau_energy_scale_dm_binned    ES per DM
output/plots/<tag>/sfs/<vsjet>/<vsele>/TauID.pdf, TauES.pdf
```

---

## 6. Output layout

```
output/
├── shapes/<ntupletag>/<era>-<tag>/<vsjet>/<vsele>/<ch>/m_vis.root           shapes, condor-merge (+ estimate)
├── condor_shapes/<era>-<ch>-<tag>.pkl, <era>-<ch>-<tag>/*.root              condor-submit
├── shapes_synced/<ntupletag>/<era>-<tag>/<vsjet>/<vsele>/<ch>/              sync
├── datacards/<tag>/<era>/<vsjet>/<vsele>/htt_mt_<cat>/                      datacard … fit, postfit, gof
└── plots/<tag>/{shapes,scans,postfits,corr,impacts,gof,sfs}/…
tau_id_es_measurement/confidence_yaml/1D_{full,closeup}_scan_<tag>_<cat>_contours.yaml
config/gof_binning/binning_<era>_mt_<bin_tag>.yaml
validation_database/<tag>/        cache of the ntuple validation (speeds up booking)
log/<stage>/<tag>/<cat>.log, combine_logs/
Tau_SFs_DT2p5/DeepTau2018v2p5_id_es_embedding<era>.json   (Run2: <era>UL)
```

`output/`, `log/`, `validation_database/`, ROOT files and logs are git-ignored. Not ignored, and so shown by
`git status` after a run: the scan intervals in `tau_id_es_measurement/confidence_yaml/`, the binning YAMLs in
`config/gof_binning/` and the correctionlib JSON in `Tau_SFs_DT2p5/` (the deliverable; the Run2 files there are
tracked). Commit them deliberately.

---

## 7. Status and known issues

**Verified on 2024C.** The rewrite was checked against the old bash driver:
- the booked histograms (31 074 units: dataset, files, cuts, weights, binning, variations) are identical;
- the estimates and synced shapes are bit-identical for mt and mm;
- the control plots are byte-identical.

**Not yet run on Run3:** `condor-*` jobs (graph and argument files tested only), `datacard` … `corrlib`
(dry-run only). `morphing_tauid.py` still uses Run2 systematic names (see the open issues).

**Physics points to check** (found during the rewrite, unchanged):
- The anti-isolated region of the QCD estimate is fixed to `id_tau_vsJet_Tight_2 < 0.5`, independent of
  `wp.vsjet` (`config/shapes/variations.py`).
- Trigger SF selections differ by sample: MC `(pt_1 > 26) * trg_wgt_single_mu24`, embedded mt
  `trg_wgt_single_mu24`, embedded mm `(pt_1>=25) * trg_wgt_single_mu24` (`config/shapes/process_selection.py`).
- TT/VV/ST/W use `(genWeight > 0 * 1)` for the generator-weight sign, which gives events with `genWeight == 0` a
  weight of 0; DY uses `(genWeight >= 0)`.
- `--es-family` plots needed `--energy_scale` to find the shifted templates. It is passed now; the old
  `PLOT_CONTROL_ES` mode crashed on this.

# TauID SF-Tool und Shell-Skript
<>
> was macht dieses tool und was ist das zentrale shell Skript zum Runnen der tauID SF ?

<details><summary>2 previous messages</summary>

> Ich schaue mir das Repository an und suche den Einstiegspunkt für die TauID-Skalenfaktoren.
>
> Das zentrale Skript ist `tau_id_es_measurement/emb_tau_id_sfs_ul.sh`; `make_sfs_18.sh` setzt die Parameter für 2018. Der Workflow bestimmt TauID-Skalenfaktoren und Tau-Energieskala gemeinsam aus Fits. Ich prüfe noch die Aufrufmodi und Voraussetzungen.
</details>

Das zentrale Shell-Skript ist **[smhtt_ul/tau_id_es_measurement/emb_tau_id_sfs_ul.sh](./smhtt_ul/tau_id_es_measurement/emb_tau_id_sfs_ul.sh:1)**.

Das Tool bestimmt **TauID-Skalenfaktoren und die Tau-Energieskala für UL-Tau-Embedding-Samples** mit DeepTau2018v2p5. Dafür:

- erzeugt es Histogramme der sichtbaren Masse `m_vis` aus Ntuples, einschließlich systematischer Variationen;
- nutzt es den `mt`-Kanal (Muon + hadronisches Tau) und eine `mm`-Kontrollregion;
- fittet es TauID-Normierung `r_EMB` und Energieskala `ES` gemeinsam mit CMS Combine, getrennt nach Zerfallsmodus und teilweise Tau-\(p_T\);
- exportiert es Korrekturen inklusive Unsicherheiten als correctionlib-JSON und `.json.gz` nach `Tau_SFs_DT2p5/`.

Das Skript führt **je Aufruf einen Schritt** aus. Diesen wählt das fünfte Argument `MODE`:

| Modus | Aufgabe |
|---|---|
| `CONDOR` | Histogrammproduktion als Condor-Jobs starten |
| `MERGE_CONDOR` | Job-Ausgaben zusammenführen |
| `SYNC` | Untergründe schätzen und Histogramme für Combine aufbereiten |
| `DATACARD` | Datacards erzeugen |
| `WORKSPACE` | Combine-Workspaces erstellen |
| `SCAN_2D` | ID-/ES-Likelihood scannen und Fitbereiche bestimmen |
| `MULTIFIT_SEP` | Finale Fits je Kategorie durchführen |
| `CORRECTION_LIB` | Skalenfaktoren als JSON exportieren |

**Die vorkonfigurierte Einstiegshilfe für 2018** ist [make_sfs_18.sh](./smhtt_ul/make_sfs_18.sh:1). Sie setzt Kanäle, Tags und Working Points und reicht ihr erstes Argument als `MODE` weiter.

Zum Ausführen muss das Arbeitsverzeichnis `smhtt_ul/` sein. Dabei gibt es einen konkreten Stolperstein: Der 2018-Wrapper ruft das Hauptskript mit `sh` auf, obwohl dieses Bash benötigt. Hier ist `sh` → `dash`; der interne Aufruf muss daher `bash` verwenden. Die `make_sfs_all_*.sh` sind lediglich tmux-Starter und enthalten noch feste `/work/jvoss/...`-Pfade sowie Verweise auf hier fehlende Jahres-Wrapper.

> ICh brauche einen Einsteig, ich bin überfordert mit dem tool. Was passiert hier übrhaupt physikalisch, warum brauchen wir es und was macht es

<details><summary>2 previous messages</summary>

> Ich erkläre dir zuerst die physikalische Idee und ordne dann die Schritte im Skript ein. Dafür prüfe ich noch, wie die Kontrollregion und die beiden Fitparameter verwendet werden.
>
> <details><summary>Searched the web</summary>
>
> Searched the web for `site.cms.cern.ch tau embedding technique muon tau simulated decays data 2019 ...`
>
> Searched the web for `https://cms-results.web.cern.ch/cms-results/public-results/publications/TAU-24-001/index.html`
>
> </details>
</details>

**Das Tool kalibriert eure Tau-Embedding-Samples anhand echter CMS-Daten.** Es bestimmt zwei Dinge: Wie stark muss man die vorhergesagte Anzahl ausgewählter Tauereignisse korrigieren? Und wie stark muss man die rekonstruierte Tauenergie korrigieren?

Die vielen Skripte organisieren diese Messung. Für den Einstieg hilft zuerst die Physik dahinter.

Ein Tau zerfällt sehr schnell. Im Detektor sehen wir seine Zerfallsprodukte. Bei einem **hadronischen Tau**, geschrieben \(\tau_h\), sind das beispielsweise geladene Pionen und Photonen; zusätzlich entsteht ein unsichtbares Neutrino. Andere Prozesse können ähnlich aussehen, besonders gewöhnliche Quark- oder Gluonjets. **DeepTau** nutzt die gemessenen Teilchen, um echte Tauzerfälle von solchen Verwechslungen zu unterscheiden. Ein Working Point wie `Tight` legt fest, wie streng die Auswahl ist. Dabei gehen auch echte Taus verloren. [CMS-Beschreibung von DeepTau](https://cms-results.web.cern.ch/cms-results/public-results/publications/TAU-24-001/index.html)

**Warum braucht ihr dafür Embedding?** Für Analysen mit Taus braucht ihr eine zuverlässige Vorhersage des Prozesses \(Z\rightarrow\tau\tau\). Er ist beispielsweise ein wichtiger Untergrund bei \(H\rightarrow\tau\tau\).

Beim Embedding nimmt man gemessene Ereignisse mit zwei Myonen, entfernt die Myonbeiträge und ersetzt sie durch simulierte Tauzerfälle. Dadurch stammen große Teile des Ereignisses aus echten Daten, etwa die begleitenden Jets. Die eingesetzten Tauzerfälle und ihre Detektorantwort werden simuliert. So entsteht eine Mischung aus Daten und Simulation. [CMS-Erklärung des Embeddings](https://cms.cern/node/1930)

**Auch diese eingebetteten Taus müssen kalibriert werden.** Die Tauauswahl kann in den eingebetteten Ereignissen etwas anders funktionieren als in echten Tauereignissen. Ebenso kann die rekonstruierte Energie leicht abweichen. Ohne Korrektur würde eure spätere Analyse eine falsche Anzahl oder eine falsche Energieverteilung von Tauereignissen vorhersagen.

Der **TauID-Skalenfaktor** beschreibt anschaulich das Verhältnis

\[
\mathrm{SF}_{\mathrm{TauID}}
=
\frac{\text{Effizienz der Tauauswahl in echten Daten}}
     {\text{Effizienz der Tauauswahl im Embedding}}.
\]

„Effizienz“ bedeutet hier: Welcher Anteil der echten Taus besteht die Auswahl?

Ein vereinfachtes Beispiel: Nach Berücksichtigung der allgemeinen Normierung und der Hintergründe sagt Embedding **1.000 ausgewählte Tauereignisse** voraus; die Daten sprechen für **950**. Dann wäre der passende Faktor ungefähr **0,95**. Später erhalten die entsprechenden eingebetteten Tauereignisse dieses zusätzliche Gewicht. Diese Zahlen sind nur ein Beispiel.

**Wie misst das Tool diesen Faktor?** Es untersucht Ereignisse, die überwiegend aus

\[
Z\rightarrow\tau\tau\rightarrow\mu+\tau_h+\text{Neutrinos}
\]

stammen. Das ist im Code der Kanal `mt`: ein Myon und ein hadronischer Taukandidat.

Es erstellt Histogramme von **`m_vis`**, der sichtbaren invarianten Masse aus Myon und sichtbaren Tauzerfallsprodukten. Die Neutrinos fehlen darin. Anschließend vergleicht es die gemessene Verteilung mit der Vorhersage aus Embedding und anderen Prozessen, beispielsweise \(t\bar t\), W+Jets und QCD.

Ein **Fit** verändert die Modellparameter so, dass Vorhersage und Daten möglichst gut zusammenpassen. Die beiden zentralen Parameter sind:

| Parameter | Physikalische Bedeutung |
|---|---|
| `r_EMB` | Skaliert den Tau-Embedding-Anteil; daraus ergibt sich die TauID-Korrektur. |
| `ES` | Verschiebt die Tauenergie; daraus ergibt sich die Energieskalenkorrektur. |

Die TauID-Korrektur verändert vor allem die **Anzahl** der vorhergesagten Ereignisse. Eine Energieverschiebung verändert auch die **Form** der Massenverteilung und kann Ereignisse über Auswahlgrenzen verschieben. Deshalb bestimmt das Tool beide Größen gemeinsam.

Zusätzlich verwendet es eine **`mm`-Kontrollregion mit zwei Myonen**. Diese hilft, die allgemeine Ereignisnormierung festzulegen. So kann der Fit besser unterscheiden, ob insgesamt zu viele Ereignisse vorhergesagt werden oder ob die Abweichung speziell mit der Tauauswahl zusammenhängt. Im Skript verbindet dafür ein gemeinsamer Normierungsparameter beide Regionen. [Zuordnung im Code](./smhtt_ul/tau_id_es_measurement/emb_tau_id_sfs_ul.sh:487)

Technisch läuft die Messung so:

```mermaid
flowchart LR
    A["Ntuples: Daten, Embedding, Hintergründe"] --> B["Histogramme"]
    B --> C["Gemeinsamer Fit von TauID und Energie"]
    C --> D["Korrekturen mit Unsicherheiten als JSON"]
```

Dein geöffnetes **[emb_tau_id_sfs_ul.sh](./smhtt_ul/tau_id_es_measurement/emb_tau_id_sfs_ul.sh:1)** steuert diese Schritte. `DATACARD` beschreibt das statistische Modell, `WORKSPACE` macht es für Combine ausführbar, `SCAN_2D` untersucht die möglichen ID-/ES-Werte und `MULTIFIT_SEP` führt die finalen Fits aus. Die Messung wird nach Tauzerfallsmodus (`DM`) und teilweise transversalem Impuls (`pT`) aufgeteilt, weil die Korrekturen davon abhängen können.

Für deinen ersten Blick in **[make_sfs_18.sh](./smhtt_ul/make_sfs_18.sh:1)** reichen zunächst drei Angaben: `mm,mt` wählt die beiden Regionen, `2018` den Datensatz und `Tight / VVLoose / Tight` die Strenge der Tauauswahl gegenüber Jets, Elektronen und Myonen. Die übrigen Tags und Pfade kannst du anschließend einordnen, sobald dieser Messablauf sitzt.

> aber ws ist mit den ntuples aus Monte cArlo

<details><summary>1 previous message</summary>

> Ich schaue nach, welche Monte-Carlo-Prozesse eingelesen werden und welche Rolle sie neben dem Embedding im Fit haben.
</details>

**Die Monte-Carlo-Ntuples werden ebenfalls gebraucht: Sie liefern vor allem die Vorhersage der anderen Prozesse, die in eurer Tauauswahl landen.** Das kam in meiner vorigen Erklärung zu kurz.

Ein **Ntuple** ist zunächst eine Tabelle: Jede Zeile beschreibt ein Ereignis, die Spalten enthalten Größen wie Impulse, Masse und TauID-Entscheidungen. Solche Tabellen gibt es für alle drei Quellen:

| Quelle | Rolle in dieser Messung |
|---|---|
| **Echte Daten** | Was CMS tatsächlich gemessen hat. |
| **Embedding** | Vorhersage des Tauanteils, dessen TauID und Energie ihr kalibrieren wollt. |
| **Monte Carlo** | Vorhersagen anderer Beiträge, etwa W+Jets, Topprozesse und Dibosonen, die ebenfalls die Auswahl bestehen. |

Im Code werden tatsächlich `data`, `DY`, `TT`, `VV`, `ST`, `W` und `EMB` eingelesen. [Prozessliste](./smhtt_ul/shapes/produce_shapes_tauid_es.py:497)

**Warum reicht ein Vergleich von Daten und Embedding allein nicht?** Weil ein Ereignis mit Myon und Taukandidat auch aus einem anderen Prozess stammen kann. Beispielsweise kann bei W+Jets ein Jet als Tau fehlidentifiziert werden. Würde man diese Ereignisse dem Embedding zuschlagen, bekäme man einen falschen TauID-Skalenfaktor.

Vereinfacht vergleicht der Fit deshalb:

\[
\text{Daten}
\;\approx\;
\mathrm{SF}\cdot\text{Embedding}
+\text{MC-Untergründe}
+\text{aus Daten geschätzte Untergründe}.
\]

Ein erfundenes Zahlenbeispiel:

- Ihr beobachtet **1.200 Ereignisse** in Daten.
- MC und weitere Hintergrundschätzungen erklären davon **250**.
- Damit bleiben ungefähr **950** für den Tauanteil.
- Embedding sagt dafür **1.000** voraus: Der passende Faktor wäre ungefähr **0,95**.

Der tatsächliche Fit nutzt zusätzlich die Form der Massenverteilung und die Unsicherheiten.

Auch **vollständig simuliertes \(Z\rightarrow\tau\tau\)** wird als `ZTT` verarbeitet. Es ermöglicht einen Vergleich mit einer reinen MC-Vorhersage. In der Embedding-Auswertung übernimmt `EMB` die Rolle dieses Tauanteils; beide werden dabei nicht als zwei unabhängige Beiträge addiert.

**Die hier erzeugten Skalenfaktoren gelten für Embedding.** Für gewöhnliche MC-Taus verwendet der Code eigene, bereits vorhandene TauID-Korrekturgewichte. Den gemessenen Embedding-Faktor sollte man daher nicht einfach zusätzlich auf sämtliche MC-Ntuples anwenden. [MC-Gewichte im Code](./smhtt_ul/config/shapes/process_selection.py:120)

> Okay das verstehe ich soweit, wie geht es weiter

<details><summary>3 previous messages</summary>

> Als Nächstes ordnen wir die Einstellungen in `make_sfs_18.sh` ein und prüfen, welche Eingaben für einen ersten Lauf vorhanden sein müssen. Ich schaue auch nach, ob in diesem Checkout schon Ergebnisse liegen, an denen du den Ablauf nachvollziehen kannst.
>
> Wo möchtest du die Analyse ausführen? In der hier sichtbaren Umgebung fehlen ROOT, CVMFS und die CMSSW-Installation für die Fits.
> - Auf einem CMS-/KIT-Rechner mit CVMFS
> - Auf meinem lokalen Rechner
> - Ich möchte den Ablauf zunächst nur verstehen
>
> **Wo möchtest du die Analyse ausführen? In der hier sichtbaren Umgebung fehlen ROOT, CVMFS und die CMSSW-Installation für die Fits.**
>
> Ich möchte den Ablauf zunächst nur verstehen
</details>

Dann schauen wir als Nächstes darauf, **wie aus den Ntuples ein Vergleich zwischen Daten und Vorhersage entsteht**. Dein geöffnetes `make_sfs_18.sh` legt dafür die Einstellungen fest.

In [make_sfs_18.sh](./smhtt_ul/make_sfs_18.sh:3) stehen zunächst diese Angaben:

| Einstellung | Bedeutung |
|---|---|
| `mm,mt` | Verwende die Myon-Kontrollregion und die Myon-Tau-Region. |
| `2018` | Untersuche die Datenperiode 2018. |
| `SFs_EMB_Run2_04_08_26__NOMINAL` | Kennzeichnet die Ntuple-Produktion, die eingelesen werden soll. |
| `T_VVL_18_ctrl_NOM` | Name dieses Analyselaufs, unter dem Ergebnisse abgelegt werden. |
| `${MODE}` | Wählt den Verarbeitungsschritt aus. |
| `Tight`, `VVLoose`, `Tight` | Tauauswahl gegenüber Jets, Elektronen und Myonen. |

**Der Unterschied zwischen den beiden Tags ist besonders hilfreich:** Der Ntuple-Tag bezeichnet die Eingaben. Der Analyse-Tag bezeichnet eure Auswertung dieser Eingaben. Dieselben Ntuples können beispielsweise mit unterschiedlichen TauID-Working-Points ausgewertet werden.

Danach passiert für jede Quelle — Daten, Embedding und MC — derselbe grundlegende Ablauf:

1. **Ereignisse auswählen.** Im `mt`-Kanal braucht man ein geeignetes Myon und einen Taukandidaten. Der Taukandidat muss unter anderem die eingestellten TauID-Anforderungen erfüllen.

2. **Ereignisse in Kategorien aufteilen.** Beispielsweise bedeutet `DM0_PT20_40`: Tauzerfallsmodus 0 und Tau-\(p_T\) zwischen 20 und 40 GeV. So kann man untersuchen, ob die Korrektur für unterschiedliche Tauarten verschieden ist.

3. **Ein Histogramm füllen.** Für jedes ausgewählte Ereignis wird `m_vis` berechnet. Ein Ereignis mit `m_vis = 63 GeV` trägt zum passenden Massenintervall bei. Bei MC und Embedding wird dabei das jeweilige Ereignisgewicht berücksichtigt.

Am Ende hast du für dieselbe Auswahl mehrere Histogramme:

- **Daten:** die beobachtete Verteilung.
- **Embedding:** die vorhergesagte Verteilung des zu kalibrierenden Tauanteils.
- **Hintergründe:** die Beiträge aus anderen Prozessen.

**Dieses Histogramm ist der nächste wichtige Orientierungspunkt.** Auf der horizontalen Achse steht `m_vis`, auf der vertikalen Achse die Ereignisanzahl beziehungsweise gewichtete Vorhersage. Die Daten werden als Punkte dargestellt; die vorhergesagten Beiträge werden übereinandergestapelt. Du kannst dann prüfen, ob ihre Summe die Daten beschreibt.

Darauf baut der Fit auf: Er verändert die Höhe des Embedding-Beitrags über `r_EMB` und dessen Verteilung über die Energieskala `ES`.

Die Werte `20.0`, `-20.0` und `0.2` im Wrapper gehören zur Vorbereitung dieser Energievariation: Sie beschreiben einen Bereich von −20 bis +20 Prozent mit einer Schrittweite von 0,2 Prozent. **Das ist der untersuchte Variationsbereich, keine bereits gemessene Unsicherheit.**

Zum Weiterlesen passt jetzt der [Block `CONTROL`](./smhtt_ul/tau_id_es_measurement/emb_tau_id_sfs_ul.sh:159): Dort siehst du den Aufruf der Histogrammproduktion und anschließend der Plotprogramme. Damit lässt sich der erste Übergang nachvollziehen: **Ntuples → Auswahl → Histogramme → Datenvergleich.**

> "M_VVL_18_full SFs_EMB_Run2_04_08_26__full M_T_18_full SFs_EMB_Run2_04_08_26__full T_VVL_18_full SFs_EMB_Run2_04_08_26__full T_T_18_full SFs_EMB_Run2_04_08_26__full" \
> Medium,Tight \
> VVLoose,Tight

<details><summary>1 previous message</summary>

> Ich schaue nach, wie diese drei Argumente eingelesen werden und wofür der JSON-Export sie verwendet.
</details>

**Diese drei Zeilen legen fest, welche bereits fertigen Fit-Ergebnisse später in einer gemeinsamen JSON-Korrekturdatei gesammelt werden.** Sie werden im Modus `CORRECTION_LIB` verwendet.

Die lange Zeichenkette enthält **vier Paare**, jeweils nach diesem Muster:

```text
Analyse-Tag   Ntuple-Tag
```

Das erste Paar ist beispielsweise:

```text
M_VVL_18_full   SFs_EMB_Run2_04_08_26__full
```

Damit kann das Skript den Speicherort der zugehörigen Fit-Ergebnisse finden. Alle vier Paare verwenden hier denselben Ntuple-Tag.

Die Analyse-Tags benennen nach der gewählten Namenskonvention diese Kombinationen:

| Analyse-Tag | TauID gegen Jets | TauID gegen Elektronen |
|---|---|---|
| `M_VVL_18_full` | Medium | VVLoose |
| `M_T_18_full` | Medium | Tight |
| `T_VVL_18_full` | Tight | VVLoose |
| `T_T_18_full` | Tight | Tight |

Die nächsten beiden Argumente

```bash
Medium,Tight \
VVLoose,Tight
```

geben an, welche Working Points gesammelt werden sollen: **zwei gegen Jets und zwei gegen Elektronen**, also alle vier Kombinationen aus der Tabelle.

Im [Exportblock](./smhtt_ul/tau_id_es_measurement/emb_tau_id_sfs_ul.sh:1081) sucht das Skript nach den vorhandenen Fit-Dateien und liest daraus TauID- und Energieskalenkorrekturen samt Unsicherheiten. Sie landen gemeinsam in:

```text
DeepTau2018v2p5_id_es_embedding2018UL.json
```

**Die vier Fits müssen vorher durchgeführt worden sein.** Diese Liste startet sie nicht automatisch. Für einen einzelnen Analyselauf gelten weiterhin die weiter oben angegebenen Working Points `Tight / VVLoose / Tight`.

Dabei fällt in deinem Wrapper eine Trennung auf: Oben ist aktuell ein Lauf mit `__NOMINAL` und `T_VVL_18_ctrl_NOM` eingestellt; die Exportliste verweist auf `__full` und die vier `*_full`-Läufe. Der Export sammelt somit andere, vorher erzeugte Ergebnisse als den oben eingestellten Lauf.

> das check ich nicht was ds ist

Das ist eine **Liste zum Einsammeln fertiger Messergebnisse**. Die langen Namen machen es unnötig schwer zu lesen.

Nehmen wir nur den Anfang:

```text
M_VVL_18_full   SFs_EMB_Run2_04_08_26__full
```

Das gehört zusammen:

- **`M_VVL_18_full`** ist der Name einer Auswertung: Tauauswahl **Medium gegen Jets**, **VVLoose gegen Elektronen**, für **2018**.
- **`SFs_EMB_Run2_04_08_26__full`** bezeichnet die Ntuple-Produktion, die dafür verwendet wurde.

Mit diesen beiden Namen findet das Skript die gespeicherten Ergebnisse dieser Auswertung.

Danach stehen drei weitere solche Paare. Insgesamt sollen Ergebnisse für **vier verschiedene Tauauswahlen** eingesammelt werden.

Die letzten beiden Zeilen sagen nochmals, welche Auswahlen berücksichtigt werden:

```text
Medium,Tight     → gegen Jets: Medium und Tight
VVLoose,Tight    → gegen Elektronen: VVLoose und Tight
```

Beide Listen werden miteinander kombiniert: **2 × 2 = 4 Kombinationen**.

Der Zweck ist: Du führst vorher vier Auswertungen durch, jede mit einer anderen Tauauswahl. **Dieser Abschnitt sammelt anschließend deren Skalenfaktoren in einer gemeinsamen Datei**, damit eine spätere Analyse die passende Korrektur für ihre Tauauswahl nachschlagen kann.

> was ist das : **Medium gegen Jets**, **VVLoose gegen Elektronen**,

**„Gegen Jets“ bedeutet: verhindern, dass ein gewöhnlicher Jet fälschlich als Tau erkannt wird.** „Gegen Elektronen“ bedeutet entsprechend: verhindern, dass ein Elektron für ein Tau gehalten wird.

Ein Taukandidat kann nämlich verschiedene Ursachen haben:

- ein echter hadronischer Tauzerfall;
- ein gewöhnlicher **Jet**, also ein Teilchenbündel aus einem Quark oder Gluon;
- ein Elektron, das ähnlich aussieht.

**DeepTau bewertet diese Verwechslungsmöglichkeiten getrennt.** Für jede Bewertung wählt man, wie streng die Auswahl sein soll. Diese Strenge heißt *Working Point*:

| Einstellung | Bedeutung |
|---|---|
| **Medium gegen Jets** | Eine mittelstrenge Anforderung, um gewöhnliche Jets auszusortieren. |
| **VVLoose gegen Elektronen** | Eine sehr lockere Anforderung, um Elektronen auszusortieren. `VVLoose` bedeutet *Very Very Loose*. |

Dein Taukandidat muss **beide Anforderungen gleichzeitig** bestehen.

Warum gibt es unterschiedliche Strengen? Eine strengere Auswahl entfernt mehr falsch erkannte Kandidaten, verliert dabei aber auch mehr echte Taus. Eine lockerere Auswahl behält mehr echte Taus, lässt dafür mehr Verwechslungen zu. [CMS-Beschreibung von DeepTau](https://cms-results.web.cern.ch/cms-results/public-results/publications/TAU-24-001/index.html)

Darum hängt auch der TauID-Skalenfaktor von der gewählten Auswahl ab: Für `Medium` wird eine andere Auswahl kalibriert als für `Tight`.

> Und das tool misst unterschiedliche wp ?

**Ja. Das Tool bestimmt TauID-Skalenfaktoren für verschiedene Working Points.** Die Working Points sind dabei vorgegeben; gemessen wird die passende Korrektur für jede Auswahl.

Deine Liste sammelt Ergebnisse für vier Kombinationen:

| Gegen Jets | Gegen Elektronen |
|---|---|
| Medium | VVLoose |
| Medium | Tight |
| Tight | VVLoose |
| Tight | Tight |

**Jede Kombination braucht eine eigene Auswertung**, weil sie unterschiedlich viele echte Taus und falsch erkannte Kandidaten durchlässt.

Im aktuellen Skript gilt:

- **Oben** wählst du die Working Points für einen einzelnen Lauf: `Tight / VVLoose / Tight` gegen Jets / Elektronen / Myonen.
- **Unten** steht, welche fertigen Ergebnisse später gemeinsam exportiert werden sollen.

Die Liste unten führt also nicht automatisch alle vier Messungen durch.

> checke den unteschied von oben und unten nicht

Die Datei enthält Einstellungen für **zwei verschiedene Arbeitsschritte**. Welcher davon ausgeführt wird, entscheidet `MODE`.

**Beim Messen verwendet das Skript die Angaben oben:**

```text
Tight      → gegen Jets
VVLoose    → gegen Elektronen
Tight      → gegen Myonen
```

Das bedeutet: **„Bestimme die Korrektur für genau diese Tauauswahl.“**

Für eine andere Auswahl müsstest du diese Angaben ändern und die Auswertung erneut durchführen. So entstehen nach und nach mehrere gespeicherte Ergebnisse.

**Beim späteren Export verwendet das Skript die Liste unten:**

```text
"M_VVL_18_full … M_T_18_full … T_VVL_18_full … T_T_18_full …"
Medium,Tight
VVLoose,Tight
```

Das bedeutet: **„Hole die Ergebnisse dieser bereits durchgeführten Auswertungen und packe sie gemeinsam in eine Korrekturdatei.“**

Du kannst dir den Ablauf so vorstellen:

```text
Oben einstellen → Auswertung durchführen → Ergebnis speichern
Oben ändern     → Auswertung durchführen → weiteres Ergebnis speichern
                                           ↓
                    Unten diese Ergebnisse zum Export auflisten
```

**Oben wählst du also, was jetzt gemessen wird. Unten wählst du, welche fertigen Messungen später zusammengefasst werden.**

> aber ich messe doch aktuell nu ŕ VVLoose für Elektronen und nix andere

**Ja, genau. Der aktuelle Lauf kalibriert nur diese eine Kombination:**

- gegen Jets: **Tight**
- gegen Elektronen: **VVLoose**
- gegen Myonen: **Tight**

`Tight` gegen Elektronen wird dabei **nicht mitgemessen**.

Die Liste unten ist für einen späteren Export vorbereitet, der Ergebnisse aus **mehreren separaten Läufen** zusammenfassen soll. Dafür müsste jemand vorher auch die anderen Kombinationen ausgewertet haben.

**Wenn du bisher nur die oben eingestellte Kombination ausgewertet hast, hast du auch nur dafür ein Ergebnis.** Die Liste unten erzeugt keine zusätzlichen Messungen.

Deine Beobachtung stimmt also: Die Exportliste ist momentan für einen größeren Umfang eingerichtet als dein einzelner Lauf oben.

> aber ich führe es doch aus h#

Ja, du führst die Datei aus. **Welche Teile darin ausgeführt werden, entscheidet aber `MODE`.**

Im Hauptskript steht sinngemäß:

```bash
if [[ $MODE == "MULTIFIT_SEP" ]]; then
    # Fit für die oben eingestellten Working Points durchführen
fi

if [[ $MODE == "CORRECTION_LIB" ]]; then
    # Fertige Ergebnisse anhand der Liste unten einsammeln
fi
```

`if` bedeutet **„nur ausführen, wenn diese Bedingung stimmt“**.

Damit gilt:

- Bei `MODE=MULTIFIT_SEP` wird deine Kombination **Tight / VVLoose / Tight** gefittet. Die Exportliste unten bleibt unbenutzt.
- Bei `MODE=CORRECTION_LIB` werden die gespeicherten Ergebnisse aus der Liste unten gesucht. Dabei laufen keine neuen Fits.

**Dass die Liste beim Aufruf mitgegeben wird, bedeutet also noch nicht, dass sie verwendet wird.**

Mit welchem vollständigen Befehl startest du `make_sfs_18.sh` im Terminal? Dann kann ich dir genau sagen, welcher Block bei dir ausgeführt wird.

> und dann erkläre mir step für step waas das emb-tau_id_sfs_ul.sh macht

<details><summary>2 previous messages</summary>

> Ich gehe das Skript von oben nach unten durch und erkläre für jeden Abschnitt, was er macht, welche Eingaben er braucht und welche Ergebnisse entstehen. Dabei trenne ich die Vorbereitung, die immer läuft, von den Blöcken, die `MODE` auswählt.
>
> Ein wichtiger Punkt im Code: Die Meldung „Producing shapes“ erscheint bei jedem Aufruf, weil sie außerhalb der `if`-Blöcke steht. Die Histogrammproduktion startet dadurch noch nicht. Außerdem bedeutet `MULTIFIT_SEP`: ein separater Fit je Tau-Kategorie; TauID und Energieskala werden darin gemeinsam bestimmt.
</details>

Wir gehen die Datei von oben nach unten durch. **Das Skript organisiert die Messung: Es ruft Programme auf, die Histogramme erzeugen, Fits durchführen und Korrekturen speichern.**

Der wichtigste Punkt beim Lesen: **Die Vorbereitung läuft bei jedem Aufruf. Danach wird nur der zu `MODE` passende Arbeitsblock ausgeführt.** Die folgenden Schritte beschreiben also den gesamten möglichen Ablauf, den du über mehrere Aufrufe durchführst.

Zeilen mit `#` sind Kommentare. `echo` gibt lediglich Text im Terminal aus.

1. **Die übergebenen Einstellungen einlesen — [ab Zeile 1](./smhtt_ul/tau_id_es_measurement/emb_tau_id_sfs_ul.sh:1)**

   Am Anfang werden die Argumente aus `make_sfs_18.sh` in Variablen gespeichert:

   ```bash
   ERA=${2}
   NTUPLETAG=${3}
   TAG=${4}
   MODE=${5}
   WP=${6}
   WP_VSe=${7}
   WP_VSmu=${8}
   ```

   `${2}` bedeutet beispielsweise: „Nimm das zweite übergebene Argument.“

   Für deinen Wrapper ergibt das unter anderem:

   | Variable | Inhalt | Bedeutung |
   |---|---|---|
   | `ERA` | `2018` | Datenperiode |
   | `NTUPLETAG` | `SFs_EMB_Run2_04_08_26__NOMINAL` | Welche Ntuple-Produktion verwendet wird |
   | `TAG` | `T_VVL_18_ctrl_NOM` | Name dieser Auswertung |
   | `MODE` | beim Start übergeben | Welcher Arbeitsschritt ausgeführt wird |
   | `WP` | `Tight` | Tauauswahl gegen Jets |
   | `WP_VSe` | `VVLoose` | Tauauswahl gegen Elektronen |
   | `WP_VSmu` | `Tight` | Tauauswahl gegen Myonen |

   Außerdem werden Energievariationsbereich, Binning-Tag und Schrittweite eingelesen.

   Die letzten drei Argumente werden als **Listen für den späteren Export** gespeichert. An dieser Stelle wird noch nichts gemessen oder eingesammelt.

2. **Gemeinsame Vorbereitung — ab Zeile 31**

   ```bash
   VARIABLES="m_vis"
   source utils/setup_ul_samples.sh ${NTUPLETAG} ${ERA}
   ```

   Das Skript legt `m_vis` als untersuchte Größe fest. Anschließend führt `source` das angegebene Hilfsskript aus. Dieses setzt die Pfade zu den Ntuples und zu zusätzlichen Gewichtungsdateien, den sogenannten *Friends*.

   **Hier werden zunächst Pfade eingestellt. Die Ereignisse werden später von der Histogrammproduktion gelesen.**

   Außerdem wird der Ausgabeordner für Datacards festgelegt, beispielsweise nach diesem Schema:

   ```text
   datacards / Ntuple-Tag / Analyse-Tag / Jahr / Jet-WP / Elektronen-WP
   ```

   So bleiben Ergebnisse verschiedener Auswertungen getrennt.

3. **Tau-Kategorien und eine Hilfsfunktion vorbereiten — ab Zeile 49**

   `all_categories` enthält die Gruppen, die getrennt ausgewertet werden sollen:

   ```text
   DM0
   DM1
   DM1011
   DM0_PT20_40
   …
   ```

   `DM` bezeichnet rekonstruierte Tauzerfallsformen. `DM1011` fasst die Modi 10 und 11 zusammen. Die Zusätze `PT20_40` und `PT40_200` teilen zusätzlich nach Tau-\(p_T\) auf.

   Danach wird `get_yaml_vals()` definiert. Diese Funktion kann später gespeicherte Scan-Ergebnisse lesen: beste ID-/ES-Werte und passende Suchbereiche.

   **Eine Funktion zu definieren führt sie noch nicht aus.** Sie wird erst in den Scan- und Fitblöcken aufgerufen.

4. **Optionale Eingabevorbereitung auswählen — ab Zeile 96**

   Hier beginnen die Bedingungen:

   ```bash
   if [[ $MODE == "COPY" ]]; then
       …
   fi
   ```

   Der Inhalt wird ausschließlich ausgeführt, wenn `MODE` genau `COPY` ist.

   | Modus | Aufgabe |
   |---|---|
   | `COPY` | Soll Ntuples mit `rsync` kopieren. |
   | `COPY_XROOTD` | Soll Ntuples über XRootD kopieren. |
   | `XSEC` | Erstellt zusätzliche Gewichtungsdateien für die MC-Normierung. |
   | `BINNING` | Bestimmt Histogrammgrenzen und speichert sie als Konfiguration. |

   Das sind vorbereitende Arbeiten. Wenn die nötigen Dateien schon vorhanden sind, werden sie für eine neue Auswertung nicht zwangsläufig erneut gebraucht.

5. **Erste Histogramme und Kontrollplots erzeugen — [`CONTROL`, ab Zeile 159](./smhtt_ul/tau_id_es_measurement/emb_tau_id_sfs_ul.sh:159)**

   Dieser Block stellt ausdrücklich den Kanal `mt` ein und ruft auf:

   ```bash
   python shapes/produce_shapes_tauid_es.py …
   ```

   Dieses Python-Programm liest Daten-, Embedding- und MC-Ntuples, wendet die Auswahl an und füllt Histogramme.

   Danach ruft das Skript Programme auf, die QCD-Hintergründe schätzen und eine Variation für mögliche Top-Kontamination im Embedding ergänzen. Schließlich werden Kontrollplots gezeichnet.

   **Ergebnis:** ROOT-Dateien mit Histogrammen und Abbildungen zum Vergleich von Daten und Vorhersage. In diesem Block wird noch kein finaler TauID-Skalenfaktor gefittet.

   Hier steht außerdem `--skip-systematic-variations`: Diese Kontrollproduktion lässt die allgemeinen systematischen Variationen aus.

6. **Die umfangreiche Histogrammproduktion organisieren — ab Zeile 214**

   Für größere Produktionen gibt es mehrere Blöcke:

   | Modus | Vorgesehene Aufgabe |
   |---|---|
   | `CONDOR` | Histogrammproduktion als Jobs auf einem Rechencluster einreichen. |
   | `CONDOR_REMNANTS` | Einen bestimmten Einzeljob erneut ausführen. |
   | `EXTENSIONS_CONDOR` | Bereits erzeugte zusätzliche Histogrammdateien mit den ursprünglichen Dateien zusammenstellen. |
   | `MERGE_CONDOR` | Die einzelnen Job-Ausgaben zu einer ROOT-Datei zusammenführen. |
   | `MERGE` | Zwei separat erzeugte Histogrammproduktionen zusammenführen. |

   Beim Zusammenführen verwendet das Skript `hadd`. Das addiert die entsprechenden Histogramme aus mehreren ROOT-Dateien.

   **Ergebnis:** zusammengeführte Histogramme, die in den nächsten Schritten verwendet werden können.

7. **Hintergründe ergänzen und Histogramme für den Fit aufbereiten — [`SYNC`, ab Zeile 366](./smhtt_ul/tau_id_es_measurement/emb_tau_id_sfs_ul.sh:366)**

   Dieser Block nimmt die bereits erzeugten Histogramme.

   Zuerst werden die zusätzlichen Hintergrundschätzungen durchgeführt. Danach ruft er auf:

   ```bash
   python shapes/convert_to_synced_shapes.py …
   ```

   Dieses Programm bringt Namen und Ordnerstruktur der Histogramme in das Format, das die folgenden Fitprogramme erwarten.

   **Ergebnis:** aufbereitete ROOT-Dateien unter `output/shapes_synced/`.

   Die benachbarten Hilfsmodi haben ergänzende Aufgaben: `PLOT_CONTROL_ES` zeichnet vorhandene Verteilungen und Energievariationen; `MAKE_SHAPE_UNC` erzeugt eine zusätzliche Formvariation für eine ausgewählte Kategorie.

8. **Das statistische Modell beschreiben — [`DATACARD`, ab Zeile 455](./smhtt_ul/tau_id_es_measurement/emb_tau_id_sfs_ul.sh:455)**

   Jetzt werden die Histogramme an das externe Programm `MorphingTauID2017` übergeben.

   Es erstellt **Datacards**. Eine Datacard beschreibt beispielsweise:

   - welche Prozesse zu den beobachteten Ereignissen beitragen;
   - welche Histogramme dazugehören;
   - welche Unsicherheiten berücksichtigt werden.

   Die Myon-Tau-Region und die Myon-Myon-Kontrollregion werden gemeinsam verwendet. Das Skript ergänzt einen gemeinsamen Normierungsparameter `r_DY_incl`, der beide Regionen verbindet.

   **Physikalischer Zweck:** Eine allgemeine Abweichung der Ereignismenge soll von einer tau-spezifischen Abweichung unterschieden werden können.

   **Ergebnis:** Datacards und zugehörige Modelldateien, getrennt nach Tau-Kategorie.

9. **Das Modell für Combine ausführbar machen — `WORKSPACE`, ab Zeile 504**

   ```bash
   combineTool.py -M T2W …
   ```

   Combine übersetzt die Datacards in einen **Workspace**: eine ROOT-Datei, die das berechenbare statistische Modell enthält.

   Dabei wird der Embedding-Anteil mit einem freien Faktor verknüpft:

   ```text
   r_EMB_<Kategorie>
   ```

   Dieser Faktor kann beim Fit angepasst werden. Ein Wert von beispielsweise `0.95` skaliert den betreffenden Embedding-Anteil auf 95 Prozent seiner ursprünglichen Vorhersage.

   **Ergebnis:** ein Workspace pro Kategorie. Seine Erstellung allein liefert noch keinen gemessenen Skalenfaktor.

10. **Untersuchen, welche ID- und ES-Werte zu den Daten passen — [`SCAN_2D`, ab Zeile 535](./smhtt_ul/tau_id_es_measurement/emb_tau_id_sfs_ul.sh:535)**

    Dieser Block verwendet den vorhandenen Workspace und untersucht Kombinationen aus:

    ```text
    r_EMB = TauID-Skalierungsfaktor
    ES    = Tauenergieverschiebung
    ```

    Für jede Kombination wird bestimmt, wie gut das Modell die Daten beschreibt. Das ergibt eine zweidimensionale „Landkarte“ der passenden Werte.

    Der Ablauf innerhalb dieses Blocks ist:

    - Zuerst einen großen Bereich untersuchen.
    - Zusätzlich ID und ES jeweils einzeln scannen, während der andere Parameter mit angepasst werden darf.
    - Die Ergebnisse in Plots und YAML-Dateien speichern.
    - Daraus einen kleineren Bereich auswählen und die Scans darin wiederholen.

    **Ergebnis:** Scanplots und die Datei mit den `closeup_scan`-Ergebnissen. Diese enthält Startwerte und Bereiche für den anschließenden Fit.

11. **Den abschließenden Fit durchführen — [`MULTIFIT_SEP`, ab Zeile 718](./smhtt_ul/tau_id_es_measurement/emb_tau_id_sfs_ul.sh:718)**

    Jetzt liest das Skript die Werte aus dem verfeinerten Scan und startet:

    ```bash
    combineTool.py -M MultiDimFit … --algo singles
    ```

    **TauID-Skalierungsfaktor und Energieskala werden gemeinsam bestimmt**, einschließlich ihrer Unsicherheiten.

    `SEP` bedeutet hier: **ein separater Fit je Tau-Kategorie**. Es bedeutet nicht, dass ID und ES unabhängig voneinander gemessen werden.

    Die verwendeten Working Points werden zusätzlich in die Ergebnisdatei geschrieben. So kann der spätere Export erkennen, zu welcher Tauauswahl die Messung gehört.

    **Ergebnis:** gespeicherte Fitwerte, Unsicherheiten, Fitresultate und Protokolle. Das sind die Ergebnisse, die später exportiert werden.

12. **Das Ergebnis kontrollieren — ab Zeile 794**

    Die folgenden Modi helfen, den Fit zu beurteilen:

    | Modus | Was wird geprüft oder dargestellt? |
    |---|---|
    | `POSTFIT_SINGLES_SHAPES` | Berechnet Histogramme vor und nach dem gespeicherten Fit. |
    | `POSTFIT_MULT_SEP` | Alternative Auswertung über `FitDiagnostics`. |
    | `GOF_SEP` | Prüft die Anpassungsgüte durch Vergleich mit künstlichen Datensätzen. |
    | `PLOT_MULTIPOSTFIT_SEP` | Zeichnet die Vorher-/Nachher-Verteilungen. |
    | `POI_CORRELATION_SEP` | Zeigt Zusammenhänge zwischen gefitteten Parametern. |
    | `IMPACTS_ALL` | Zeigt, wie stark einzelne Unsicherheitsquellen ID und ES beeinflussen. |

    Beispielsweise kann eine Unsicherheitsquelle den gemessenen TauID-Faktor stärker verschieben als eine andere.

    Im aktuellen Skript sind einige dieser Diagnoseblöcke ausdrücklich auf einzelne Kategorien wie `DM1` eingeschränkt. Sie bearbeiten deshalb nicht automatisch die gesamte Kategorienliste vom Anfang.

13. **Fertige Messwerte als Korrekturdatei exportieren — [`CORRECTION_LIB`, ab Zeile 1081](./smhtt_ul/tau_id_es_measurement/emb_tau_id_sfs_ul.sh:1081)**

    **Hier wird die lange Liste aus den letzten drei Argumenten verwendet.**

    Das Skript sucht anhand der Analyse-Tags, Ntuple-Tags und Working Points nach vorhandenen Fitdateien. Fehlende Dateien werden gemeldet und übersprungen.

    Anschließend liest `friends/create_xpog_json_v15.py` die gespeicherten ID-/ES-Ergebnisse und schreibt sie in eine correctionlib-Datei, für 2018 beispielsweise:

    ```text
    Tau_SFs_DT2p5/DeepTau2018v2p5_id_es_embedding2018UL.json
    ```

    Dazu kommen die komprimierte `.json.gz`-Datei und Ergebnisplots.

    **Dieser Block liest fertige Messungen ein. Er startet keine zusätzlichen Working-Point-Fits.**

14. **Abbildungen für eine Dokumentation vorbereiten — `LATEX`, ab Zeile 1173**

    Der letzte Modus ruft ein Programm auf, das LaTeX-Dateien für die Darstellung der Ergebnisse erzeugt.

Beim Nachvollziehen helfen noch zwei konkrete Eigenheiten dieser Datei: Die Meldung **„Producing shapes“ steht außerhalb der Bedingungen** und erscheint deshalb auch bei anderen Modi. Außerdem starten einige Scan- und Fitblöcke Kategorien mit `&` im Hintergrund; ein zurückgekehrter Shellaufruf bedeutet dort noch nicht, dass alle Ergebnisse fertig sind.

Die genannten Blöcke erklären den vorgesehenen Arbeitsablauf. Einige Hilfsblöcke enthalten ältere Pfade oder Schnittstellen — etwa beim Condor-Aufruf — und müssten vor einem tatsächlichen Lauf abgestimmt werden.

> Jan meinte wir sollten erstmal verstehen wie wir unsere histos erzeugen. Also bis 211

<details><summary>1 previous message</summary>

> Dann konzentrieren wir uns auf Zeile 1–211 und den Weg von den Ntuples zu den Histogrammen und Kontrollplots. Ich schaue dafür auch in das Python-Programm, das im `CONTROL`-Block aufgerufen wird.
</details>

Dann ist unser Ziel zunächst: **verstehen, wie aus den Ereignissen in den Ntuples `m_vis`-Histogramme und daraus Kontrollplots werden.**

Bis Zeile 211 sieht der Weg so aus:

```text
Ntuples → Ereignisse auswählen → Gewichte anwenden
        → Histogramme füllen → Hintergründe ergänzen → Plots zeichnen
```

Wir verfolgen dafür den Aufruf mit `MODE=CONTROL`.

1. **Die Einstellungen übernehmen — Zeile 1–35**

   Am Anfang werden Jahr, Ntuple-Tag, Analyse-Tag und Working Points aus `make_sfs_18.sh` übernommen.

   ```bash
   VARIABLES="m_vis"
   ```

   Damit steht fest, welche Größe histogrammiert wird: die sichtbare Masse des Myon-Tau-Systems.

   **`m_vis` steht bereits im Ntuple.** Die Histogrammproduktion liest diesen Wert für jedes ausgewählte Ereignis aus.

2. **Die Eingabedateien bestimmen — Zeile 35**

   ```bash
   source utils/setup_ul_samples.sh ${NTUPLETAG} ${ERA}
   ```

   [setup_ul_samples.sh](./smhtt_ul/utils/setup_ul_samples.sh:6) setzt den Basisordner der Ntuples. Der Ntuple-Tag bestimmt, welche Produktion verwendet wird.

   Welche Samples darunter gesucht werden, legt [file_names.py](./smhtt_ul/config/shapes/file_names.py:141) fest. Für 2018 und `mt` sind das beispielsweise SingleMuon-Daten, MuTau-Embedding und verschiedene MC-Samples.

   Die `XSEC_FRIENDS` liefern ergänzende Informationen zur MC-Normierung. Ein *Friend* ergänzt zusätzliche Spalten zu den Ereignissen.

3. **Die Histogrammgrenzen festlegen — `BINNING`, Zeile 135–150**

   Ein Histogramm braucht Intervalle, zum Beispiel:

   ```text
   30–35 GeV | 35–40 GeV | 40–45 GeV | …
   ```

   Der separate Modus `BINNING` bestimmt solche Grenzen aus den ausgewählten Daten und speichert sie als YAML-Datei. Bei `MODE=CONTROL` wird dieser Block übersprungen.

   Für deine Einstellung `BIN_TAG=T_VVL_18_nom` sucht die Histogrammproduktion nach:

   ```text
   config/gof_binning/binning_2018_mt_T_VVL_18_nom.yaml
   ```

   Diese Datei fehlt im sichtbaren Checkout. Deshalb verwendet der Code das Standardbinning: **24 Bins von 30 bis 150 GeV, jeweils 5 GeV breit**.

   Deine geöffnete `binning_2018_et.yaml` gehört zum Elektron-Tau-Kanal und wird für diesen `mt`-Aufruf nicht verwendet. Die Auswahl des Binnings steht in [tauid_measurement_binning.py](./smhtt_ul/config/shapes/tauid_measurement_binning.py:12).

4. **Den `CONTROL`-Block betreten — Zeile 159–165**

   ```bash
   if [[ $MODE == "CONTROL" ]]; then
       source utils/setup_root.sh
       all_categories=("DM0_PT20_40" "Inclusive")
       CHANNELS=('mt')
   ```

   Hier wird ROOT eingerichtet und ausdrücklich **nur der Kanal `mt`** ausgewählt. Das überschreibt das ursprüngliche `mm,mt`.

   Die beiden Kategorien bedeuten:

   | Kategorie | Auswahl |
   |---|---|
   | `DM0_PT20_40` | Tauzerfallsmodus 0 und Tau-\(p_T\) zwischen 20 und 40 GeV |
   | `Inclusive` | Keine zusätzliche Zerfallsmodus-Aufteilung; Tau-\(p_T\) mindestens 20 GeV |

   **Diese Shell-Liste bestimmt hier nur, welche Kategorien anschließend geplottet werden.** Das Python-Programm erzeugt die Histogramme für alle dort konfigurierten Kategorien.

   `setup_shapes.sh` legt außerdem den Ausgabeordner und den Namen `m_vis.root` fest.

5. **Die Ereignisse auswählen und gewichten — Aufruf ab Zeile 169**

   ```bash
   python shapes/produce_shapes_tauid_es.py …
   ```

   **Hier startet die eigentliche Histogrammproduktion.**

   Das Programm verbindet drei Dinge: Eingabedateien, Auswahlbedingungen und Histogrammdefinitionen.

   Die Ereignisauswahl steht in [channel_selection.py](./smhtt_ul/config/shapes/channel_selection.py:28). Für deinen 2018-`mt`-Aufruf werden unter anderem verlangt:

   - Myon und Taukandidat haben entgegengesetzte Ladungen.
   - Der Taukandidat besteht `Tight / VVLoose / Tight`.
   - Das Myon ist isoliert und erfüllt die Triggeranforderung.
   - Tau-\(p_T>20\) GeV, Myon-\(p_T>25\) GeV und `mt_1 < 65` GeV.

   Zusätzlich wird geprüft, zu welcher Tau-Kategorie das Ereignis gehört.

   Die Gewichte stehen in [process_selection.py](./smhtt_ul/config/shapes/process_selection.py:117). Daten werden grundsätzlich gezählt; MC und Embedding erhalten passende Gewichte für Normierung und bereits bekannte Korrekturen.

   Im aktuellen Aufruf fehlt `--apply-tauid`. Daher wird der vorhandene **Embedding-TauID-Skalenfaktor** nicht zusätzlich angewendet. Die **TauID-Auswahl** über die Working Points bleibt trotzdem aktiv.

6. **Die Histogramme füllen und speichern**

   Für jedes Ereignis, das die Bedingungen erfüllt, wird sein `m_vis`-Wert dem passenden Bin zugeordnet.

   Beispiel für das Intervall 60–65 GeV:

   ```text
   Ereignis A: m_vis = 61 GeV, Gewicht = 1,2
   Ereignis B: m_vis = 64 GeV, Gewicht = 0,8

   Bininhalt = 1,2 + 0,8 = 2,0
   ```

   Das geschieht getrennt für Prozesse und Kategorien. Eine ROOT-Datei enthält daher **viele Histogramme**, beispielsweise für Embedding und verschiedene MC-Beiträge in `DM0_PT20_40`.

   Gespeichert wird nach diesem Schema:

   ```text
   output/shapes_ctrl/<Ntuple-Tag>/2018-<Analyse-Tag>/Tight/VVLoose/mt/m_vis.root
   ```

   `--skip-systematic-variations` lässt die allgemeinen Unsicherheitsvariationen aus. Zusätzliche Kontrollregionen, etwa mit gleicher Ladung, werden trotzdem für die Hintergrundschätzung erzeugt.

7. **Weitere Hintergrundhistogramme ergänzen — Zeile 186**

   ```bash
   python shapes/do_estimations.py … --do-qcd --do-emb-tt …
   ```

   Dieses Programm arbeitet auf der gerade erzeugten ROOT-Datei. Es ergänzt eine QCD-Hintergrundschätzung aus Kontrollregionen und Variationen für mögliche Top-Kontamination im Embedding.

   **Die grundlegenden Histogramme existieren zu diesem Zeitpunkt bereits.**

8. **Die beiden Kontrollplots zeichnen — Zeile 188–193**

   ```bash
   for CATEGORY in "${all_categories[@]}"
   ```

   Jetzt wird die oben gesetzte Liste verwendet: Es werden Plots für `DM0_PT20_40` und `Inclusive` gezeichnet.

   Der Plotter liest die Histogramme aus `m_vis.root`, stellt die Daten als Punkte dar und stapelt die vorhergesagten Beiträge. `--normalize-by-bin-width` teilt die Bin-Inhalte für die Darstellung durch die jeweilige Binbreite.

   Die Zeilen 195–209 sind auskommentiert und werden nicht ausgeführt. Zeile 211 beendet den `CONTROL`-Block.

Der zentrale nächste Codeabschnitt zum Nachvollziehen ist [get_analysis_units() in produce_shapes_tauid_es.py](./smhtt_ul/shapes/produce_shapes_tauid_es.py:274): Dort werden **Sample, Ereignisauswahl und Kategorie mit Histogrammdefinition** zusammengefügt.

> bash-5.1$ gfal-ls root://cmsdcache-kit-disk.gridka.de/store/skaiser/CROWN
> gfal-ls error: 2 (No such file or directory) - Failed to stat file (No such file or directory)
> bash-5.1$ gfal-ls root://cmsdcache-kit-disk.gridka.de/store/skaiser/CROWN

<details><summary>1 previous message</summary>

> Ich gleiche den Pfad mit `setup_ul_samples.sh` ab.
</details>

In deinem Befehl fehlt **`user`** zwischen `/store` und `/skaiser`. Das Skript verwendet `/store/user/${USER}/CROWN/...`.

Versuche:

```bash
gfal-ls root://cmsdcache-kit-disk.gridka.de//store/user/skaiser/CROWN/
```

Wenn auch dort „No such file or directory“ erscheint, liste zuerst das übergeordnete Verzeichnis:

```bash
gfal-ls root://cmsdcache-kit-disk.gridka.de//store/user/skaiser/
```

Dann siehst du, welche Ordner tatsächlich vorhanden sind.

**Das Skript setzt momentan voraus, dass die Ntuples unter deinem Benutzernamen liegen.** Falls Jan sie unter seinem Benutzer abgelegt hat, muss der Eingabepfad dessen Speicherort verwenden.

> Ich will das ganze für unsere ntuples aus bash-5.1$ gfal-ls root://cmsdcache-kit-disk.gridka.de//store/user/skaiser/CROWN/ntuples
> tauid_2024C_mm_all_revised_v1
> tauid_2024C_mm_all_v3
> tauid_2024C_mt_all_revised_v1
> tauid_2024C_mt_all_v3
>  machen, dazu müssen wir die files anpassen bzw auf 2024C umbauen

<details><summary>12 previous messages</summary>

> Ich passe zuerst die Histogrammproduktion bis Zeile 211 für eure 2024C-Ntuples an. Dabei prüfe ich die vorhandenen 2024C-Konfigurationen, die getrennten Eingabepfade für `mt` und `mm` sowie die Auswahlbedingungen und Gewichte.
>
> <details><summary>Ran a command</summary>
>
> - Ran `pwd; rg --files --hidden -g AGENTS.md -g '!.git/**' -g '!datasets/**' -g '!Dumbledraw/**' -g '!fake-factor-application/**' -g '!ntuple_processor/**'; ls -la; rg -n '2024C|revised_v1|all_v3|tauid_2024' --glob '*.py' --glob '*.sh' --glob '*.yaml' --glob '*.md' -g '!datasets/**' -g '!fake-factor-application/**' -g '!Dumbledraw/**' -g '!ntuple_processor/**' .`
>
> </details>
>
> Nein nichts anpassen !!!
>
> Neue files
>
> Verstanden: Ich erstelle ausschließlich neue Dateien für 2024C. Die bestehenden Skripte und Konfigurationen bleiben unverändert.
>
> <details><summary>Ran a command</summary>
>
> - Ran `nl -ba config/shapes/file_names_2024C.py; nl -ba config/shapes/file_names_2024C_revised.py; cat config/shapes/file_names_2024C.md; nl -ba utils/setup_root.sh; ls -ld /cvmfs /cvmfs/sft.cern.ch; command -v root gfal-ls xrdfs xrdcp python3`
>
> </details>
>
> Welche Ntuple-Produktion sollen die neuen 2024C-Dateien standardmäßig verwenden?
> - all_revised_v1
> - all_v3
>
> Welche Luminosität für 2024C (in pb⁻¹ oder fb⁻¹) und welche Myon-Trigger/Offline-Schwellen habt ihr für diese Ntuples vereinbart? Falls das noch offen ist, lasse ich diese Werte ausdrücklich als erforderliche Einstellungen offen.
>
> **Welche Ntuple-Produktion sollen die neuen 2024C-Dateien standardmäßig verwenden?**
>
> all_revised_v1
>
> **Welche Luminosität für 2024C (in pb⁻¹ oder fb⁻¹) und welche Myon-Trigger/Offline-Schwellen habt ihr für diese Ntuples vereinbart? Falls das noch offen ist, lasse ich diese Werte ausdrücklich als erforderliche Einstellungen offen.**
>
> Ich dachte das ist noch nict wichtig
>
> Für das Finden und Prüfen der Ntuples brauchen wir die Luminosität noch nicht. Sie wird nötig, sobald wir MC und Daten auf derselben Skala vergleichen; die Triggerauswahl bestimmt bereits, welche Ereignisse ins Histogramm kommen. Ich verwende `all_revised_v1` als Standard und lasse diese Physikeinstellungen in den neuen Dateien zunächst offen.
>
> Wir machen es anders, wir passen die aktuelle file doch an, mache alles rückgägig und sag mir eher was ich machen muss, dass das Skript bis Zeile 211 läuft
>
> Ich habe bisher nur Dateien gelesen und nichts angelegt oder geändert. Es gibt daher keine Änderungen von mir rückgängig zu machen. Ich erkläre dir jetzt die nötigen Änderungen an der bestehenden Pipeline bis Zeile 211, ohne selbst etwas zu bearbeiten.
>
> <details><summary>Explored 8 files, 2 searches, ran 3 commands</summary>
>
> <details><summary>Explored 5 files, a search</summary>
>
> - Read `./ntuple_processor/booking.py`
> - Read `./config/shapes/process_selection.py`
> - Read `./ntuple_processor/utils/__init__.py`
> - Searched for `class WarnDict|WarnDict` in `ntuple_processor`
> - Read `./plotting/plot_shapes_control_es_shifts.py`
> - Read `./shapes/produce_shapes_tauid_es.py`
>
> </details>
>
> - Ran `ps -eo pid,ppid,stat,args`
>
> <details><summary>Explored 5 files, a search</summary>
>
> - Read `./ntuple_processor/booking.py`
> - Read `./plotting/plot_shapes_control_es_shifts.py`
> - Searched for `Rootfile_parser|def __init__` in `rootfile_parser.py`
> - Read `./config/shapes/channel_selection.py`
> - Read `./make_sfs_18.sh`
> - Read `./utils/setup_ul_samples.sh`
>
> </details>
>
> - Ran `git -c safe.directory=/home/sebastian/mnt/work/Embedding/SMHTT_UL/smhtt_ul -c core.fsmonitor=false status --short --untracked-files=no --ignore-submodules=all`
>
> - Ran `git -c safe.directory=/home/sebastian/mnt/work/Embedding/SMHTT_UL/smhtt_ul status --short; nl -ba config/shapes/file_names_2024C.py; nl -ba config/shapes/file_names_2024C_revised.py; nl -ba make_sfs_18.sh; nl -ba utils/setup_ul_samples.sh; nl -ba tau_id_es_measurement/emb_tau_id_sfs_ul.sh | sed -n '1,211p'`
>
> </details>
</details>

**Ich habe keine Dateien verändert oder angelegt. Es gibt daher nichts von mir rückgängig zu machen.** Du bekommst zunächst nur die Anleitung.

Für den Bereich bis Zeile 211 ist `MODE=CONTROL` relevant. Du musst das Skript dafür nicht abschneiden: Die späteren Blöcke werden bei diesem Modus übersprungen.

Für eure 2024C-Ntuples sind folgende Änderungen nötig:

1. **Den Einstieg auf eure Produktion umstellen**

   In [make_sfs_18.sh](./smhtt_ul/make_sfs_18.sh:3) müssten diese Angaben ersetzt werden:

   | Einstellung | Neuer Wert |
   |---|---|
   | Shell-Aufruf | `bash` statt `sh` |
   | Kanal für den ersten Versuch | `mt` |
   | Ära | `2024` |
   | Ntuple-Tag | `tauid_2024C_mt_all_revised_v1` |
   | Analyse-Tag | beispielsweise `T_VVL_2024C_ctrl` |

   `Tight / VVLoose / Tight` können zunächst eure ausgewählten Working Points bleiben. Die Exportlisten am Ende sind für `CONTROL` unbenutzt.

   **Warum `2024` statt `2024C`?** Eure vorhandene Samplekonfiguration verwendet den Schlüssel `"2024"`. Die Beschränkung auf Periode C steckt in der Sampleauswahl.

2. **Den Eingabepfad richtig setzen**

   [setup_ul_samples.sh](./smhtt_ul/utils/setup_ul_samples.sh:6) kennt momentan nur die Run-2-Ären. Für `2024` wird `NTUPLES` deshalb noch nicht gesetzt.

   Für euren ersten `mt`-Lauf soll der Basisordner voraussichtlich sein:

   ```text
   /store/user/skaiser/CROWN/ntuples/tauid_2024C_mt_all_revised_v1/CROWNRun/
   ```

   Prüfe zuerst dessen tatsächliche Struktur:

   ```bash
   gfal-ls root://cmsdcache-kit-disk.gridka.de//store/user/skaiser/CROWN/ntuples/tauid_2024C_mt_all_revised_v1/
   ```

   Der vorhandene Leser erwartet darunter:

   ```text
   CROWNRun/2024/<Sample-Name>/mt/<Datei>.root
   ```

   Wichtig: Bei `--xrootd` setzt dieser Leser den Server selbst davor. Er erwartet als Basis einen **`/store/...`-Pfad**, keine vollständige `root://...`-URL. Das gilt auch für die Friend-Pfade. Ob passende `CROWNFriends/xsec` vorhanden sind, müssen wir prüfen.

3. **Die richtigen Sample-Namen importieren**

   In [produce_shapes_tauid_es.py](./smhtt_ul/shapes/produce_shapes_tauid_es.py:25) wird bislang die Run-2-Sampleliste importiert.

   Für eure überarbeitete Produktion wäre der Import:

   ```python
   from config.shapes.file_names_2024C_revised import files
   ```

   Diese vorhandene Datei enthält die 2024-Samples mit der überarbeiteten Diboson-Auswahl. Die Namen müssen zu den tatsächlich vorhandenen Ntuple-Ordnern passen.

4. **Die Ereignisauswahl um einen 2024-Zweig ergänzen**

   [channel_selection.py](./smhtt_ul/config/shapes/channel_selection.py:28) besitzt bislang keine Triggerauswahl für 2024 und bricht bei dieser Ära ab.

   Dort müssen die **Triggerzweige und dazugehörigen Myon-\(p_T\)-Anforderungen eurer Produktion** eingetragen werden. Die TauID-Anforderungen können nur verwendet werden, wenn die entsprechenden Zweige in euren Ntuples vorhanden sind.

5. **Die Gewichtung für 2024 ergänzen**

   Auch [process_selection.py](./smhtt_ul/config/shapes/process_selection.py:49) ist noch auf Run 2 ausgelegt. Betroffen sind unter anderem Luminosität, MC-Normierung sowie Myon-/Trigger- und Embedding-Gewichte.

   **Hier wird die Luminosität für diesen bestehenden Workflow bereits benötigt:** Beim Vorbereiten der MC-Histogramme ruft er `lumi_weight()` auf; diese Funktion akzeptiert momentan kein `2024`.

   Dafür müssen wir die vorhandenen Gewichtszweige prüfen und die passende 2024C-Normierung eintragen. Einfach die 2018-Werte weiterzuverwenden würde falsche Histogramminhalte ergeben.

6. **Zuerst die Histogrammdatei erzeugen, danach Hintergrundschätzung und Plot prüfen**

   Der Aufruf in **Zeile 169–179** erzeugt `m_vis.root`. Das wäre unser erster überprüfbarer Meilenstein.

   Anschließend kommen zwei weitere Aufgaben bis Zeile 211: Die Hintergrundschätzung in Zeile 186 enthält Annahmen aus der bisherigen Analyse; der Plotter ab Zeile 190 kennt noch keine 2024-Beschriftung. Außerdem passen im sichtbaren Checkout einige Imports beziehungsweise Plotter-Schnittstellen nicht zur eingebundenen `ntuple_processor`-/Dumbledraw-Version.

**Unser konkreter nächster Schritt ist daher die Verzeichnisauflistung aus Punkt 2.** Damit können wir den Eingabepfad sicher festlegen, bevor du an Selektion und Gewichten arbeitest.

> was ist das : T_VVL_18_ctrl_NOM \

Das ist **der frei gewählte Name dieser Auswertung**, im Hauptskript heißt er `TAG`.

Die Abkürzungen bedeuten hier vermutlich:

| Bestandteil | Bedeutung |
|---|---|
| `T` | Tight gegen Jets |
| `VVL` | VVLoose gegen Elektronen |
| `18` | Jahr 2018 |
| `ctrl` | Kontrollauswertung |
| `NOM` | Nominal, also die zentrale Variante |

Der Name wird für **Ausgabeordner und Dateinamen** verwendet.

Für eure Auswertung könntest du beispielsweise schreiben:

```bash
T_VVL_2024C_ctrl_NOM \
```

**Der Name selbst stellt nichts Physikalisches ein.** Jahr, Working Points und Verarbeitungsschritt werden durch die anderen Argumente festgelegt. `NOM` im Namen schaltet beispielsweise keine Variationen ab.

Das `\` am Ende bedeutet: **Der Shell-Befehl geht in der nächsten Zeile weiter.**

> mache ich nur nominal ?

**Im bisherigen `CONTROL`-Aufruf erzeugst du hauptsächlich nominale Histogramme.** Entscheidend ist diese Option:

```bash
--skip-systematic-variations
```

Sie überspringt die allgemeinen systematischen Variationen, beispielsweise veränderte Jetenergien oder Pileup-Gewichte.

Zusätzlich entstehen aber Histogramme für Kontrollregionen und später Variationen zur möglichen Top-Kontamination im Embedding. Daher ist die Ausgabe nicht ausschließlich nominal.

**`NOM` in `T_VVL_18_ctrl_NOM` ist nur ein Namensbestandteil.** Ob Variationen erzeugt werden, bestimmen die Programmoptionen.

Für euren ersten Schritt — Ntuples einlesen, Auswahl verstehen und Histogramme prüfen — ist diese nominale Produktion ein sinnvoller Einstieg.

> hab ich es richtig angepasst ?

<details><summary>2 previous messages</summary>

> Ich prüfe deine Änderungen in `make_sfs_18.sh` und wie sie im Hauptskript verarbeitet werden. Ich ändere dabei nichts.
>
> <details><summary>Explored 2 files, a search, ran a command</summary>
>
> <details><summary>Explored 2 files, a search</summary>
>
> - Searched for `2024|2024C|revised_v1` in `channel_selection.py`
> - Read `./config/shapes/file_names_2024C.py`
> - Read `./config/shapes/file_names_2024C_revised.py`
>
> </details>
>
> - Ran `nl -ba make_sfs_18.sh; nl -ba utils/setup_ul_samples.sh; nl -ba tau_id_es_measurement/emb_tau_id_sfs_ul.sh | sed -n '1,52p'; nl -ba tau_id_es_measurement/emb_tau_id_sfs_ul.sh | sed -n '134,193p'; sed -n '20,31p' shapes/produce_shapes_tauid_es.py; bash -n make_sfs_18.sh; bash -n tau_id_es_measurement/emb_tau_id_sfs_ul.sh`
>
> </details>
</details>

**Jahr, Ntuple-Tag und Analyse-Tag hast du passend angepasst:**

```text
2024
tauid_2024C_mt_all_revised_v1
First_try_Run3_2024C
```

In [make_sfs_18.sh](./smhtt_ul/make_sfs_18.sh:3) würde ich noch Folgendes ändern:

1. **Zeile 3: `bash` statt `sh`**, weil das Hauptskript Bash-Funktionen verwendet:

   ```bash
   bash tau_id_es_measurement/emb_tau_id_sfs_ul.sh \
   ```

2. **Zeile 4: zunächst `mt` statt `mm,mt`**, passend zu deiner ausgewählten Ntuple-Produktion. Im `CONTROL`-Block wird ohnehin nur `mt` verarbeitet.

3. **Zeile 16: den Binning-Tag verständlich benennen**, beispielsweise:

   ```bash
   T_VVL_2024C_nom \
   ```

   Das ist ebenfalls ein Name. Eine entsprechende Binning-Datei müsste später erzeugt werden; solange sie fehlt, verwendet die Histogrammproduktion Standardgrenzen.

Die 2018-Exportliste unten wird bei `CONTROL` nicht verwendet und kann für diesen Schritt zunächst stehen bleiben.

**Damit ist der Einstieg vorbereitet, aber die gesamte 2024-Pipeline noch nicht lauffähig.** Als Nächstes müssen wir [setup_ul_samples.sh](./smhtt_ul/utils/setup_ul_samples.sh:19) bearbeiten: Dort wird `NTUPLES` bisher nur für 2016–2018 gesetzt. Danach folgen Sampleimport sowie die 2024-Auswahl und Gewichte.

Die Bash-Syntaxprüfung besteht. Ich habe nichts geändert und keine Histogrammproduktion gestartet.

> was muss ich als nächstes ändern ?

<details><summary>2 previous messages</summary>

> Ich schaue mir den aktuellen Stand von `setup_ul_samples.sh` an und zeige dir die nächste Änderung. Ich bearbeite nichts.
>
> <details><summary>Explored 6 files</summary>
>
> - Read `./config/shapes/file_names_2024C_revised.py`
> - Read `./tau_id_es_measurement/emb_tau_id_sfs_ul.sh`
> - Read `./utils/setup_ul_samples.sh`
> - Read `./make_sfs_18.sh`
> - Read `./shapes/produce_shapes_tauid_es.py`
> - Read `./ntuple_processor/booking.py`
>
> </details>
</details>

Den `2024`-Zweig hast du bereits ergänzt. **Als Nächstes korrigierst du dort die Pfade für den XRootD-Leser.**

Ersetze in [setup_ul_samples.sh](./smhtt_ul/utils/setup_ul_samples.sh:25) den neuen Zweig durch:

```bash
elif [[ $ERA == *"2024"* ]]; then
    NTUPLES="${KINGMAKER_BASEDIR_PATH}"
    XSEC_FRIENDS="${XSEC_FRIENDS_PATH}"
fi
```

**Warum?** Im Histogrammaufruf steht `--xrootd`. Der verwendete Leser setzt den Server selbst vor die Pfade. Deshalb erwartet er hier:

```text
/store/user/skaiser/CROWN/ntuples/…
```

und keine vollständige `root://…`-Adresse.

`${USER}` in Zeile 6 und 8 darf bleiben, wenn dein Benutzer auf dem ausführenden Rechner tatsächlich `skaiser` heißt. Andernfalls müssen diese Eingabepfade ausdrücklich auf `skaiser` zeigen.

**Danach kommt der Sampleimport:** In [produce_shapes_tauid_es.py](./smhtt_ul/shapes/produce_shapes_tauid_es.py:25) ersetzt du

```python
from config.shapes.file_names import files
```

durch

```python
from config.shapes.file_names_2024C_revised import files
```

Damit verwendet die Histogrammproduktion eure überarbeitete 2024-Sampleauswahl.

Außerdem steht in `make_sfs_18.sh` noch `sh`: Diesen Aufruf weiterhin auf **`bash`** ändern. Selektion und Gewichte prüfen wir anschließend, bevor du die Produktion startest.

> Jan meinte wir machen es ohne den mode copy und copyxrootd

Dann lest ihr die Ntuples **direkt vom dCache über XRootD**, ohne sie vorher zu kopieren.

Für euren Ablauf bedeutet das:

- Die Blöcke `COPY` und `COPY_XROOTD` können stehen bleiben. Bei `MODE=CONTROL` werden sie übersprungen.
- **`--xrootd` im Histogrammaufruf ab Zeile 169 bleibt aktiv.** Diese Option ermöglicht das direkte Lesen.
- In `setup_ul_samples.sh` verwendet ihr im 2024-Zweig die `/store/...`-Pfade:

  ```bash
  NTUPLES="${KINGMAKER_BASEDIR_PATH}"
  XSEC_FRIENDS="${XSEC_FRIENDS_PATH}"
  ```

Der verwendete Ntuple-Leser ergänzt die Serveradresse selbst.

**Die zuvor vorgeschlagene Pfadänderung passt also zu Jans Vorgehen.** Als Nächstes müssen Sampleauswahl, Selektion und Gewichte für 2024 stimmen; einen Kopierschritt braucht ihr dafür nicht.

> als erstes sollen wir xsec ausführen

<details><summary>2 previous messages</summary>

> Ich prüfe, was der `XSEC`-Block einliest und wo er die Friend-Dateien speichert. Dabei schaue ich auch nach den noch fest eingetragenen Run-2-Pfaden.
>
> <details><summary>Explored 5 files, a search, a list</summary>
>
> - Read `./tau_id_es_measurement/emb_tau_id_sfs_ul.sh`
> - Read `./utils/setup_ul_samples.sh`
> - Read `./make_sfs_18.sh`
> - Read `./friends/build_friend_tree.py`
> - Searched for `datasets.json|sample_database|build_friend_tree|CROWNFriends|generator_weight|nevents` in `friends`
> - Listed files
> - Read `./friends/build_friend_tree.py`
>
> </details>
</details>

Dann ist **`XSEC` euer erster Arbeitsschritt**. Dafür brauchen wir tatsächlich noch keine Luminosität oder Triggerauswahl.

Dieser Modus erstellt für jede MC-Datei eine zusätzliche Friend-Datei mit drei Größen:

- `numberGeneratedEventsWeight`: \(1/N_\text{generierte Ereignisse}\)
- `crossSectionPerEventWeight`: Wirkungsquerschnitt des Samples
- `negative_events_fraction`: Normierungsinformation aus den Generatorgewichten

Die Werte werden aus einer **`datasets.json`** gelesen. Daten und Embedding werden übersprungen.

**Zuerst musst du den Datenbankpfad in [Zeile 131](./smhtt_ul/tau_id_es_measurement/emb_tau_id_sfs_ul.sh:131) ersetzen.** Dort steht noch:

```text
/work/jvoss/KingMaker_v15_Run2/sample_database/nanoAOD_v15/datasets.json
```

Ihr braucht die zu euren **2024-Ntuples passende `datasets.json`**. `file_names_2024C.py` ersetzt sie nicht: Diese Python-Datei enthält nur die Sampleauswahl.

**Außerdem muss ich die Pfadempfehlung nach Modus unterscheiden:** Der Histogrammleser erwartet bei `--xrootd` einen `/store/...`-Pfad. Der XSEC-Produzent erwartet dagegen vollständige `root://...`-Adressen.

Für den XSEC-Aufruf kannst du deshalb unabhängig davon verwenden:

```bash
--basepath "${KINGMAKER_BASEDIR}" \
--outputpath "${KINGMAKER_BASEDIR_XROOTD}${XSEC_FRIENDS_PATH}"
```

Damit liest er die Ntuples direkt vom dCache und schreibt die neu erzeugten Friends nach `CROWNFriends/xsec/`. Ein vorheriger `COPY`-Schritt entfällt.

Nach dem korrekten Datenbankpfad und dem Wechsel von `sh` auf `bash` im Wrapper wäre der Aufruf aus `smhtt_ul/`:

```bash
bash make_sfs_18.sh XSEC
```

**Wo liegt die `datasets.json`, mit der eure 2024-Ntuples produziert wurden?** Das ist jetzt die entscheidende fehlende Angabe.

> wan brauche ich die file_names_2024C.py

**Die `file_names_2024C.py` brauchst du bei der Histogrammproduktion.** Sie legt fest, **welche Samples eingelesen werden**: Daten, Embedding, DY, Top, W+Jets usw.

Die beiden Dateien haben unterschiedliche Aufgaben:

| Arbeitsschritt | Datei | Aufgabe |
|---|---|---|
| `XSEC` | `datasets.json` | Liefert Wirkungsquerschnitte und Normierungsinformationen für die MC-Friends. |
| `CONTROL` | `file_names_2024C.py` | Bestimmt, aus welchen Samples Histogramme erzeugt werden. |

**Für den aktuellen Schritt `XSEC` wird `file_names_2024C.py` noch nicht verwendet.** Der XSEC-Produzent sucht die Ntuple-Dateien selbst im Eingabeverzeichnis.

Vor der Histogrammproduktion muss der Import in `produce_shapes_tauid_es.py` auf die passende Sampleliste zeigen. Für eure überarbeitete Produktion hatten wir dafür vorgesehen:

```python
from config.shapes.file_names_2024C_revised import files
```

Die Variante `_revised` enthält die überarbeitete Diboson-Sampleauswahl.

> `file_names_2024C.py` ist noch nicht richtig, wir verwenden aktuell das hier :                          Samples (selected Scopes: ['mt'])                        CROWNBase.py:162\
> &#x20;          ┏━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┳━━━━━━┳━━━━━━━━━━━━━━━━━┳━━━━━━━━━━━━━┓                 \
> &#x20;          ┃ Samplenick                          ┃ Era  ┃ Sampletype      ┃ NanoAOD     ┃                 \
> &#x20;          ┡━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━╇━━━━━━╇━━━━━━━━━━━━━━━━━╇━━━━━━━━━━━━━┩                 \
> &#x20;          │ Muon0_Run2024C-MINIv6NANOv15-v1     │ 2024 │ data            │ nanoAOD_v15 │                 \
> &#x20;          │ Muon1_Run2024C-MINIv6NANOv15-v1     │ 2024 │ data            │ nanoAOD_v15 │                 \
> &#x20;          │ Run2024_MuTauEmbedding              │ 2024 │ embedding       │ nanoAOD_v15 │                 \
> &#x20;          │ DYto2E-2Jets_Bin-0J-MLL-50_TuneCP5… │ 2024 │ dyjets_amcatnlo │ nanoAOD_v15 │                 \
> &#x20;          │ DYto2E-2Jets_Bin-1J-MLL-50_TuneCP5… │ 2024 │ dyjets_amcatnlo │ nanoAOD_v15 │                 \
> &#x20;          │ DYto2E-2Jets_Bin-2J-MLL-50_TuneCP5… │ 2024 │ dyjets_amcatnlo │ nanoAOD_v15 │                 \
> &#x20;          │ DYto2E-2Jets_Bin-MLL-10to50_TuneCP… │ 2024 │ dyjets_amcatnlo │ nanoAOD_v15 │                 \
> &#x20;          │ DYto2Mu-2Jets_Bin-0J-MLL-50_TuneCP… │ 2024 │ dyjets_amcatnlo │ nanoAOD_v15 │                 \
> &#x20;          │ DYto2Mu-2Jets_Bin-1J-MLL-50_TuneCP… │ 2024 │ dyjets_amcatnlo │ nanoAOD_v15 │                 \
> &#x20;          │ DYto2Mu-2Jets_Bin-2J-MLL-50_TuneCP… │ 2024 │ dyjets_amcatnlo │ nanoAOD_v15 │                 \
> &#x20;          │ DYto2Mu-2Jets_Bin-MLL-10to50_TuneC… │ 2024 │ dyjets_amcatnlo │ nanoAOD_v15 │                 \
> &#x20;          │ DYto2Tau-2Jets_Bin-0J-MLL-50_TuneC… │ 2024 │ dyjets_amcatnlo │ nanoAOD_v15 │                 \
> &#x20;          │ DYto2Tau-2Jets_Bin-1J-MLL-50_TuneC… │ 2024 │ dyjets_amcatnlo │ nanoAOD_v15 │                 \
> &#x20;          │ DYto2Tau-2Jets_Bin-2J-MLL-50_TuneC… │ 2024 │ dyjets_amcatnlo │ nanoAOD_v15 │                 \
> &#x20;          │ DYto2Tau-2Jets_Bin-MLL-10to50_Tune… │ 2024 │ dyjets_amcatnlo │ nanoAOD_v15 │                 \
> &#x20;          │ TTto2L2Nu_TuneCP5_13p6TeV_powheg-p… │ 2024 │ ttbar           │ nanoAOD_v15 │                 \
> &#x20;          │ TTto4Q_TuneCP5_13p6TeV_powheg-pyth… │ 2024 │ ttbar           │ nanoAOD_v15 │                 \
> &#x20;          │ TTtoLNu2Q_TuneCP5_13p6TeV_powheg-p… │ 2024 │ ttbar           │ nanoAOD_v15 │                 \
> &#x20;          │ TBbarQto2Q-t-channel-4FS_TuneCP5_1… │ 2024 │ singletop       │ nanoAOD_v15 │                 \
> &#x20;          │ TBbarQtoLNu-t-channel-4FS_TuneCP5\_… │ 2024 │ singletop       │ nanoAOD_v15 │                 \
> &#x20;          │ TbarBQto2Q-t-channel-4FS_TuneCP5_1… │ 2024 │ singletop       │ nanoAOD_v15 │                 \
> &#x20;          │ TbarBQtoLNu-t-channel-4FS_TuneCP5\_… │ 2024 │ singletop       │ nanoAOD_v15 │                 \
> &#x20;          │ TWminusto2L2Nu_TuneCP5_13p6TeV_pow… │ 2024 │ singletop       │ nanoAOD_v15 │                 \
> &#x20;          │ TWminusto4Q_TuneCP5_13p6TeV_powheg… │ 2024 │ singletop       │ nanoAOD_v15 │                 \
> &#x20;          │ TWminustoLNu2Q_TuneCP5_13p6TeV_pow… │ 2024 │ singletop       │ nanoAOD_v15 │                 \
> &#x20;          │ TbarWplusto2L2Nu_TuneCP5_13p6TeV_p… │ 2024 │ singletop       │ nanoAOD_v15 │                 \
> &#x20;          │ TbarWplusto4Q_TuneCP5_13p6TeV_powh… │ 2024 │ singletop       │ nanoAOD_v15 │                 \
> &#x20;          │ TbarWplustoLNu2Q_TuneCP5_13p6TeV_p… │ 2024 │ singletop       │ nanoAOD_v15 │                 \
> &#x20;          │ WWto2L2Nu_TuneCP5_13p6TeV_powheg-p… │ 2024 │ diboson         │ nanoAOD_v15 │                 \
> &#x20;          │ WWtoLNu2Q_TuneCP5_13p6TeV_powheg-p… │ 2024 │ diboson         │ nanoAOD_v15 │                 \
> &#x20;          │ WWto4Q_TuneCP5_13p6TeV_powheg-pyth… │ 2024 │ diboson         │ nanoAOD_v15 │                 \
> &#x20;          │ WZto3LNu_TuneCP5_13p6TeV_powheg-py… │ 2024 │ diboson         │ nanoAOD_v15 │                 \
> &#x20;          │ WZtoLNu2Q_TuneCP5_13p6TeV_powheg-p… │ 2024 │ diboson         │ nanoAOD_v15 │                 \
> &#x20;          │ WZto2L2Q_TuneCP5_13p6TeV_powheg-py… │ 2024 │ diboson         │ nanoAOD_v15 │                 \
> &#x20;          │ ZZto4L_TuneCP5_13p6TeV_powheg-pyth… │ 2024 │ diboson         │ nanoAOD_v15 │                 \
> &#x20;          │ ZZto2L2Nu_TuneCP5_13p6TeV_powheg-p… │ 2024 │ diboson         │ nanoAOD_v15 │                 \
> &#x20;          │ ZZto2L2Q_TuneCP5_13p6TeV_powheg-py… │ 2024 │ diboson         │ nanoAOD_v15 │                 \
> &#x20;          │ ZZto2Nu2Q_TuneCP5_13p6TeV_powheg-p… │ 2024 │ diboson         │ nanoAOD_v15 │                 \
> &#x20;          │ WtoENu-2Jets_TuneCP5_13p6TeV_amcat… │ 2024 │ wjets           │ nanoAOD_v15 │                 \
> &#x20;          │ WtoMuNu-2Jets_TuneCP5_13p6TeV_amca… │ 2024 │ wjets           │ nanoAOD_v15 │                 \
> &#x20;          │ WtoTauNu-2Jets_TuneCP5_13p6TeV_amc… │ 2024 │ wjets           │ nanoAOD_v15 │                 \

<details><summary>2 previous messages</summary>

> Ich gleiche die Liste mit den beiden vorhandenen 2024C-Konfigurationen ab. Da die Ausgabe die langen Namen kürzt, kann ich daraus die Sample-Gruppen prüfen, aber die vollständigen Versionssuffixe nicht bestätigen.
>
> <details><summary>Explored 3 files, a search, ran a command</summary>
>
> <details><summary>Explored 3 files, a search</summary>
>
> - Read `./shapes/produce_shapes_tauid_es.py`
> - Read `./config/shapes/file_names_2024C.py`
> - Read `./config/shapes/file_names_2024C_revised.py`
> - Searched for `^from config.shapes.file_names` in `build_binning.py`
>
> </details>
>
> - Ran `python3 -B - <<'PY'
> import ast
> from pathlib import Path
> for name in ('file_names_2024C.py', 'file_names_2024C_revised.py'):
>     path = Path('config/shapes') / name
>     tree = ast.parse(path.read_text())
>     print(name)
>     for node in tree.body:
>         if isinstance(node, ast.Assign) and any(isinstance(target, ast.Name) and target.id == 'common_files_2024' for target in node.targets):
>             samples = ast.literal_eval(node.value)
>             for group, names in samples.items():
>                 print(f'  {group}: {len(names)}')
>                 if group == 'VV':
>                     for sample in names:
>                         print(f'    {sample}')
>             print(f'  mt total including 2 data + 1 embedding: {sum(map(len, samples.values())) + 3}')
> PY`
>
> </details>
</details>

**Die sichtbare Sampleauswahl passt bereits zu [file_names_2024C_revised.py](./smhtt_ul/config/shapes/file_names_2024C_revised.py:60).**

Der Unterschied zu `file_names_2024C.py` liegt bei den **Dibosonen (`VV`)**:

| Datei | Diboson-Auswahl |
|---|---|
| `file_names_2024C.py` | 3 inklusive Samples: `WW`, `WZ`, `ZZ` |
| `file_names_2024C_revised.py` | Eure 10 getrennten Zerfallsamples: 3 WW, 3 WZ, 4 ZZ |

Die anderen Samplelisten sind zwischen beiden Dateien identisch. Eure gepostete Auswahl enthält insgesamt **41 Samples**.

Für die spätere Histogrammproduktion kannst du deshalb in [produce_shapes_tauid_es.py](./smhtt_ul/shapes/produce_shapes_tauid_es.py:25) verwenden:

```python
from config.shapes.file_names_2024C_revised import files
```

Wenn du stattdessen den Namen `file_names_2024C.py` behalten möchtest, müsste dort der `VV`-Block durch die zehn Einträge aus der `_revised`-Datei ersetzt werden.

**Die vollständigen Versionssuffixe kann ich anhand deiner gekürzten Ausgabe noch nicht bestätigen.** Dafür braucht es die vollständigen Sample-Namen beziehungsweise Ordnernamen.

Für euren aktuellen ersten Schritt **`XSEC`** bleibt weiterhin die passende `datasets.json` entscheidend; diese Sampleliste wird dort nicht verwendet. Ich habe nichts geändert.

> was muss ich in setup_ul_samples.sh abändern ?

<details><summary>2 previous messages</summary>

> Ich prüfe den aktuellen Stand und zeige dir die Änderung passend zu eurem ersten Schritt `XSEC`. Ich bearbeite die Datei nicht.
>
> <details><summary>Explored 5 files</summary>
>
> - Read `./friends/build_friend_tree.py`
> - Read `./ntuple_processor/booking.py`
> - Read `./utils/setup_ul_samples.sh`
> - Read `./tau_id_es_measurement/emb_tau_id_sfs_ul.sh`
> - Read `./make_sfs_18.sh`
>
> </details>
</details>

**Für euren ersten Schritt `XSEC` ist `setup_ul_samples.sh` jetzt passend eingerichtet — sofern `${USER}` auf dem ausführenden Rechner `skaiser` ist.**

Den ergänzten Zweig lässt du so:

```bash
elif [[ $ERA == *"2024"* ]]; then
    NTUPLES=$KINGMAKER_BASEDIR
fi
```

Damit ergeben sich für eure Produktion diese Adressen:

```text
Eingabe:
root://cmsdcache-kit-disk.gridka.de//store/user/skaiser/CROWN/ntuples/tauid_2024C_mt_all_revised_v1/CROWNRun/

Ausgabe:
root://cmsdcache-kit-disk.gridka.de//store/user/skaiser/CROWN/ntuples/tauid_2024C_mt_all_revised_v1/CROWNFriends/xsec/
```

**Für `XSEC` müssen diese vollständigen `root://…`-Adressen erhalten bleiben.** Die zuvor besprochenen reinen `/store/...`-Pfade betreffen den späteren Histogrammleser.

Prüfe deinen Benutzernamen mit:

```bash
echo "$USER"
```

Falls dort etwas anderes als `skaiser` steht, ersetze `${USER}` in Zeile 6 und 8 durch `skaiser`.

Vor dem Start fehlt im Wrapper weiterhin der Wechsel von **`sh` auf `bash`**. Den `datasets.json`-Pfad im XSEC-Block hast du inzwischen auf eure KingMaker-Installation umgestellt; dessen Existenz und Inhalt müssen zum Lauf passen.

> brauche ich das elif überhaupt

**Nein, in deiner aktuellen Datei ist der ganze `if`-/`elif`-Block überflüssig.** Alle Zweige machen dasselbe:

```bash
NTUPLES=$KINGMAKER_BASEDIR
```

Du kannst deshalb den gesamten Block von `if` bis `fi` durch diese eine Zeile ersetzen:

```bash
NTUPLES="${KINGMAKER_BASEDIR}"
```

Damit wird der Eingabepfad unabhängig vom Jahr gesetzt. Für euren aktuellen **`XSEC`-Schritt** bleibt es dabei die benötigte vollständige `root://…`-Adresse.

> Muss das was angepasst werden : friends/build_friend_tree.py

<details><summary>2 previous messages</summary>

> Ich prüfe, ob `build_friend_tree.py` feste Annahmen zu 2018 enthält oder mit euren 2024-Ntuples und der neuen `datasets.json` arbeiten kann.
>
> <details><summary>Explored 3 files, a search, a list</summary>
>
> - Searched for `2016|2017|2018|2024|sample_type|generator_weight|nevents|xsec|era|channel` in `build_friend_tree.py`
> - Listed files in `datasets.json`
> - Read `./friends/build_friend_tree.py`
> - Read `./tau_id_es_measurement/emb_tau_id_sfs_ul.sh`
> - Read `./utils/setup_ul_samples.sh`
>
> </details>
</details>

**Für den Wechsel von 2018 auf 2024 muss `friends/build_friend_tree.py` grundsätzlich nicht umgebaut werden.** Es liest das Jahr aus dem Dateipfad. `2018` in Zeile 59 ist nur ein Beispiel im Kommentar.

Damit es mit euren Ntuples funktioniert, müssen diese Voraussetzungen stimmen:

- **Ordnerstruktur:** Das Skript erwartet unter `CROWNRun/`:
  ```text
  2024/<Sample-Name>/mt/<Datei>.root
  ```
- **ROOT-Inhalt:** Die Ereignisse müssen im Baum `ntuple` liegen.
- **`datasets.json`:** Alle gefundenen Sample-Namen müssen darin enthalten sein. Für MC werden insbesondere `nick`, `sample_type`, `nevents`, `xsec` und `generator_weight` benötigt. Daten und Embedding werden anhand ihres Typs übersprungen.

Luminosität, Trigger und TauID-Working-Points werden hier noch nicht verwendet. Die passende `datasets.json` hast du bereits im Shell-Aufruf eingetragen; ihren Inhalt konnte ich hier nicht prüfen.

**Eine konkrete Sache fehlt aber aktuell in `setup_ul_samples.sh`:** Dort sehe ich wieder nur die Zweige für 2016–2018. Für `2024` bleibt `NTUPLES` damit unset.

Ersetze den **gesamten** `if`-/`elif`-Block am Ende durch:

```bash
NTUPLES="${KINGMAKER_BASEDIR}"
```

Das ist die nötige Pfadkorrektur vor eurem XSEC-Lauf; am Python-Produzenten ist zunächst keine Jahresanpassung nötig.

> Okay wie rufe ich es dann auf

<details><summary>2 previous messages</summary>

> Ich prüfe kurz die beiden Shell-Dateien, damit der Aufruf zu deinem aktuellen Stand passt.
>
> <details><summary>Explored 3 files</summary>
>
> - Read `./make_sfs_18.sh`
> - Read `./utils/setup_ul_samples.sh`
> - Read `./tau_id_es_measurement/emb_tau_id_sfs_ul.sh`
>
> </details>
</details>

**Vorher noch in `make_sfs_18.sh`, Zeile 3, `sh` durch `bash` ersetzen:**

```bash
bash tau_id_es_measurement/emb_tau_id_sfs_ul.sh \
```

Dann im Verzeichnis **`smhtt_ul`** ausführen:

```bash
bash make_sfs_18.sh XSEC
```

`XSEC` wird damit als `MODE` an das Hauptskript übergeben. Es startet die Erzeugung der MC-Normierungs-Friends für `tauid_2024C_mt_all_revised_v1`.

Dein 2024-Zweig in `setup_ul_samples.sh` ist inzwischen vorhanden und setzt `NTUPLES`.

> warum nicht sh

Weil das Hauptskript **Bash-spezifische Syntax** verwendet, zum Beispiel Arrays:

```bash
all_categories=("DM0" "DM1" "DM1011")
```

und Bedingungen dieser Form:

```bash
if [[ $MODE == "XSEC" ]]; then
```

Diese Schreibweisen gehören nicht zum allgemeinen `sh`-Standard. Auf manchen Rechnern startet `sh` beispielsweise die Shell `dash`, die das nicht unterstützt.

Mit

```bash
bash tau_id_es_measurement/emb_tau_id_sfs_ul.sh …
```

wählst du ausdrücklich den passenden Interpreter.

**Auch wenn dein Terminal bereits Bash verwendet:** Ein Aufruf mit `sh skript.sh` startet für dieses Skript erneut den Interpreter `sh`. Deshalb muss auch der Aufruf **innerhalb** von `make_sfs_18.sh` auf `bash` geändert werden.

> wir nehmen sh , was muss ich machen zum Starten

Im Verzeichnis **`smhtt_ul`**, in dem `make_sfs_18.sh` liegt:

```bash
sh make_sfs_18.sh XSEC
```

Damit startest du den `XSEC`-Block für eure eingestellte 2024C-Produktion. Er liest die MC-Ntuples und erzeugt die Normierungs-Friends.

Falls eine Fehlermeldung erscheint, poste sie vollständig.

> bash-5.1$ pwd
> /work/skaiser/Embedding/SMHTT_UL/smhtt_ul
> bash-5.1$ sh make_sfs_18.sh XSEC
> tauid_2024C_mt_all_revised_v1
> Tight
> TES precision: 0.2
> MY WP,WP_VSe,WP_VSmu is:  Tight VVLoose Tight
> KINGMAKER_BASEDIR: root://cmsdcache-kit-disk.gridka.de//store/user/skaiser/CROWN/ntuples/tauid_2024C_mt_all_revised_v1/CROWNRun/
> XSEC: root://cmsdcache-kit-disk.gridka.de//store/user/skaiser/CROWN/ntuples/tauid_2024C_mt_all_revised_v1/CROWNFriends/xsec/
> [INFO] Trying to source LCG stack: /cvmfs/sft.cern.ch/lcg/views/LCG_108/x86_64-el9-gcc15-opt/setup.sh
> [INFO] Successfully sourced LCG stack.
> ##############################################################################################
> #      Checking xsec friends directory                                                       #
> ##############################################################################################

**Bis hier ist kein Fehler zu sehen.** Die Pfade sind gesetzt, die ROOT-/LCG-Umgebung wurde geladen und der `XSEC`-Block wurde erreicht.

Jetzt kommt der Aufruf von `friends/build_friend_tree.py`. Als Nächstes sollte etwa erscheinen:

```text
Collecting ntuples from root://…/CROWNRun/*/*/*/*.root
Found … ntuples
```

Danach beginnt die Friend-Produktion mit einem Fortschrittsbalken. **Fertig ist der Schritt erst bei `Done`.**

Falls die Ausgabe an dieser Stelle stehen bleibt, kannst du **in einem zweiten Terminal** prüfen, ob der Python-Prozess noch läuft:

```bash
pgrep -af '[b]uild_friend_tree.py'
```

Vor der ersten `Collecting`-Meldung importiert Python unter anderem ROOT und XRootD und lädt die `datasets.json`. Die gezeigte Ausgabe bestätigt daher noch nicht, dass bereits Ntuples gefunden oder verarbeitet wurden.

> da steht aber zeug das gar nicht stimmt

<details><summary>4 previous messages</summary>

> Ich prüfe, welche Angaben noch aus der 2018-Vorlage stammen und was beim `XSEC`-Lauf tatsächlich verwendet wird. Ich ändere nichts.
>
> Welche konkrete Zeile stimmt nicht — aus der Terminalausgabe oder aus `make_sfs_18.sh`? Kopiere bitte die betreffende Zeile hier hinein.
>
> <details><summary>Explored 4 files</summary>
>
> - Read `./friends/build_friend_tree.py`
> - Read `./make_sfs_18.sh`
> - Read `./tau_id_es_measurement/emb_tau_id_sfs_ul.sh`
> - Read `./utils/setup_ul_samples.sh`
>
> </details>
>
> **Welche konkrete Zeile stimmt nicht — aus der Terminalausgabe oder aus make_sfs_18.sh? Kopiere bitte die betreffende Zeile hier hinein.**
>
> Tight TES precision: 0.2 MY WP,WP_VSe,WP_VSmu is:  Tight VVLoose Tight
</details>

**Diese Angaben sind für den `XSEC`-Lauf irrelevant.** Sie werden am Anfang des Skripts immer ausgegeben — unabhängig vom gewählten Modus.

Sie stammen aus `make_sfs_18.sh`:

| Ausgabe | Tatsächliche Bedeutung |
|---|---|
| `Tight` | Der eingestellte Working Point gegen Jets |
| `TES precision: 0.2` | Die eingestellte Schrittweite für spätere Energievariationen; **keine gemessene Präzision** |
| `Tight VVLoose Tight` | Die eingestellten Working Points gegen Jets, Elektronen und Myonen |

**`XSEC` verwendet diese Einstellungen nicht.** Es braucht die Ntuple-Pfade und die Sampleinformationen aus `datasets.json`, um die Normierungs-Friends zu erzeugen.

Die Ausgabe ist deshalb missverständlich: Sie zeigt Einstellungen für spätere Arbeitsschritte, obwohl gerade nur `XSEC` läuft.

Du kannst die drei betreffenden `echo`-Zeilen auskommentieren oder später in den `CONTROL`-Block verschieben. Das verändert lediglich die Terminalausgabe, nicht die Berechnung.

> brauche ich diese friends für mm nicht ?

**Ja, auch die MC-Ntuples im `mm`-Kanal brauchen diese XSEC-Friends.** Die Gewichte dienen der MC-Normierung und sind unabhängig davon, ob du Taus untersuchst.

| Samples im `mm`-Kanal | XSEC-Friends benötigt? |
|---|---|
| MC: DY, Top, Dibosonen, W+Jets … | **Ja** |
| Daten: Muon0 und Muon1 | Nein |
| MuMu-Embedding | Nein |

Euer aktueller Lauf durchsucht die Produktion:

```text
tauid_2024C_mt_all_revised_v1
```

Die separate `mm`-Produktion wird damit **nicht automatisch mitverarbeitet**. Auch `mm,mt` im Wrapper ändert daran nichts: `XSEC` durchsucht den angegebenen Basisordner.

Für `mm` stellst du deshalb im Wrapper den Ntuple-Tag auf

```text
tauid_2024C_mm_all_revised_v1
```

und startest anschließend erneut:

```bash
sh make_sfs_18.sh XSEC
```

Damit werden die Friends unter der jeweiligen `mm`-Produktion in `CROWNFriends/xsec/` abgelegt.

> ist nicht problematisch, dass da mm und mt steht

**Für `XSEC` ist `mm,mt` unproblematisch.** Dieser Modus verwendet die Kanalliste nicht.

Er durchsucht stattdessen den durch den **Ntuple-Tag** festgelegten Ordner:

- `tauid_2024C_mt_all_revised_v1` → Dateien der `mt`-Produktion
- `tauid_2024C_mm_all_revised_v1` → Dateien der `mm`-Produktion

`mm,mt` bewirkt bei `XSEC` also nicht, dass automatisch beide Produktionen verarbeitet werden.

Du kannst die Angabe für diesen Schritt stehen lassen. Entscheidend ist, dass **Ntuple-Tag und damit Eingabe- und Ausgabeordner zur gewünschten Produktion passen**. Bei der späteren Histogrammproduktion müssen wir die Kanalauswahl gesondert betrachten.

> wie jetzt starten

Im Verzeichnis `/work/skaiser/Embedding/SMHTT_UL/smhtt_ul`:

```bash
sh make_sfs_18.sh XSEC
```

Verarbeitet wird die Produktion, deren **Ntuple-Tag in Zeile 6 von `make_sfs_18.sh`** steht — also deine aktuell eingestellte `mt`- oder `mm`-Produktion.

> was brauche ich jetzt für das binning ?

<details><summary>3 previous messages</summary>

> Ich prüfe den aktuellen `BINNING`-Block und welche Eingaben `gof/build_binning.py` für eure 2024C-Produktion verwendet.
>
> <details><summary>Explored 6 files, 2 searches, a list</summary>
>
> - Read `./make_sfs_18.sh`
> - Read `./utils/setup_ul_samples.sh`
> - Searched for `MODE == "BINNING"|build_binning.py|MODE == "CONTROL"` in `emb_tau_id_sfs_ul.sh`
> - Read `./tau_id_es_measurement/emb_tau_id_sfs_ul.sh`
> - Read `./gof/build_binning.py`
> - Read `./gof/build_binning.py`
> - Read `./config/shapes/tauid_measurement_binning.py`
> - Searched for `2024|2024C` in `channel_selection.py`
> - Listed files in `gof_binning`
>
> </details>
>
> <details><summary>Explored 3 files</summary>
>
> - Read `./gof/build_binning.py`
> - Read `./tau_id_es_measurement/emb_tau_id_sfs_ul.sh`
> - Read `./config/shapes/tauid_measurement_binning.py`
>
> </details>
</details>

Für das **Binning** legt ihr die Grenzen der `m_vis`-Histogramme fest. Das Programm verwendet ausgewählte **Datenereignisse** und bestimmt ungefähr zehn Intervalle mit ähnlich vielen Ereignissen pro Kategorie.

In deinem aktuellen Stand müssen dafür diese Punkte stimmen:

1. **Wieder die `mt`-Produktion auswählen**

   In `make_sfs_18.sh` steht momentan der `mm`-Tag. Der `BINNING`-Block verarbeitet jedoch ausdrücklich `mt`. Verwende deshalb:

   ```text
   tauid_2024C_mt_all_revised_v1
   ```

2. **Einen passenden Binning-Tag setzen**

   Ersetze dort `T_VVL_18_nom` beispielsweise durch:

   ```text
   T_VVL_2024C_nom
   ```

   Unter diesem Namen wird die Binning-Datei gespeichert und später wiedergefunden.

3. **Die Kategorien im `BINNING`-Block festlegen**

   Füge direkt vor `CHANNELS=('mt')` ein:

   ```bash
   all_categories=("DM0_PT20_40" "Inclusive")
   CHANNELS=('mt')
   ```

   Diese beiden Kategorien sind vorhanden und passen zu euren ersten Kontrollplots. Momentan übernimmt der Block die allgemeine Liste vom Skriptanfang; darin stehen auch `DM0`, `DM1` und `DM1011`, deren Definitionen in der Python-Konfiguration auskommentiert sind.

4. **Für den Binning-Aufruf die `/store/...`-Pfade verwenden**

   Anders als der XSEC-Produzent ergänzt der hier verwendete Ntuple-Leser die Serveradresse selbst. Ändere deshalb **im `BINNING`-Aufruf**:

   ```bash
   --directory "${KINGMAKER_BASEDIR_PATH}" --tag "${BIN_TAG}" \
   ```

   und die Friend-Angabe zu:

   ```bash
   --${CHANNEL}-friend-directory "${XSEC_FRIENDS_PATH}" \
   ```

   Die vollständigen URLs für `XSEC` bleiben davon unberührt.

5. **Die Python-Seite für 2024 vorbereiten**

   In [gof/build_binning.py](./smhtt_ul/gof/build_binning.py:4) steht noch der Run-2-Sampleimport. Für eure Produktion wäre es:

   ```python
   from config.shapes.file_names_2024C_revised import files
   ```

   Außerdem braucht `channel_selection.py` die passende **2024-Trigger- und Ereignisauswahl**. Sie entscheidet, welche Datenereignisse zur Bestimmung der Grenzen beitragen.

   Ein weiterer Punkt im aktuellen Programm: Obwohl die Grenzen nur aus Daten berechnet werden, bereitet es auch MC-Prozesse mit deren Gewichten vor. Deshalb blockieren bislang auch die fehlenden 2024-Gewichtsdefinitionen. Für eine reine Binning-Bestimmung wäre eine Beschränkung dieser Vorbereitung auf Daten sinnvoll.

**Erst nach diesen Anpassungen** lautet der Aufruf:

```bash
sh make_sfs_18.sh BINNING
```

Mit dem vorgeschlagenen Tag entsteht:

```text
config/gof_binning/binning_2024_mt_T_VVL_2024C_nom.yaml
```

Der nächste fachlich notwendige Schritt ist die **2024-Ereignisauswahl**: Welche Myon-Triggerzweige und Offline-Schwellen eure Ntuples verwenden. Die Luminosität geht in die Berechnung dieser Datengrenzen selbst nicht ein.

> das kann ich doch so lassen wie es aktuell ist : **ür den Binning-Aufruf die `/store/...`-Pfade verwenden**
>
> Anders als der XSEC-Produzent ergänzt der hier verwendete Ntuple-Leser die Serveradresse selbst. Ändere deshalb **im `BINNING`-Aufruf**:
> ```
> --directory "${KINGMAKER_BASEDIR_PATH}" --tag "${BIN_TAG}" \
> ```
>
> und die Friend-Angabe zu:
> ```
> --${CHANNEL}-friend-directory "${XSEC_FRIENDS_PATH}" \
> ```

<details><summary>2 previous messages</summary>

> Ich prüfe den aktuellen Aufruf und wie der Leser daraus den Dateipfad zusammensetzt. Entscheidend ist, welchen Inhalt `NTUPLES` und `XSEC_FRIENDS` jetzt haben.
>
> <details><summary>Explored 3 files, a search, ran a command</summary>
>
> - Ran `python3 -B - <<'PY'
> import os
> server = 'root://cmsdcache-kit-disk.gridka.de:1094'
> base = 'root://cmsdcache-kit-disk.gridka.de//store/user/skaiser/CROWN/ntuples/tauid_2024C_mt_all_revised_v1/CROWNRun/'
> print('/'.join([server, os.path.join(base, '2024', 'SAMPLE', 'mt', 'DATEI.root')]))
> PY`
>
> <details><summary>Explored 3 files, a search</summary>
>
> - Read `./utils/setup_ul_samples.sh`
> - Searched for `MODE == "BINNING"` in `emb_tau_id_sfs_ul.sh`
> - Read `./shapes/utils.py`
> - Read `./ntuple_processor/booking.py`
>
> </details>
>
> </details>
</details>

**Mit dem aktuell sichtbaren Code solltest du die beiden Angaben für `BINNING` ändern.** `NTUPLES` und `XSEC_FRIENDS` enthalten momentan vollständige `root://…`-Adressen.

Der Binning-Leser setzt aber selbst die Serveradresse davor. In [booking.py](./smhtt_ul/ntuple_processor/booking.py:268) würde dadurch sinngemäß entstehen:

```text
root://SERVER/root://SERVER//store/user/skaiser/…
```

Das ist ein falsch zusammengesetzter Dateipfad. Dasselbe passiert bei den Friends.

Deshalb **nur im `BINNING`-Aufruf** die vorhandenen Pfadvariablen verwenden:

```bash
--directory "${KINGMAKER_BASEDIR_PATH}" --tag "${BIN_TAG}" \
```

und:

```bash
--${CHANNEL}-friend-directory "${XSEC_FRIENDS_PATH}" \
```

Die Unterscheidung kommt von den beiden Programmen:

| Programm | Erwartete Eingabe |
|---|---|
| `build_friend_tree.py` für `XSEC` | Vollständige `root://…`-Adresse |
| Datasetleser für `BINNING` | `/store/…`-Pfad; ergänzt den Server selbst |

**Deine funktionierende XSEC-Konfiguration bleibt dabei unverändert.**

> was das : `channel_selection.p`y

**[channel_selection.py](./smhtt_ul/config/shapes/channel_selection.py:8) legt fest, welche Ereignisse eure Auswahl bestehen und in die Histogramme eingehen dürfen.**

Für den Kanal `mt` prüft sie beispielsweise:

- Haben Myon und Taukandidat entgegengesetzte Ladungen?
- Besteht der Taukandidat die eingestellten Working Points?
- Hat das Ereignis den geforderten Myon-Trigger bestanden?
- Sind Myon- und Tau-\(p_T\) groß genug?
- Ist das Myon ausreichend isoliert?

Ein Ereignis muss die Auswahlbedingungen erfüllen, um berücksichtigt zu werden.

Die Dateien haben unterschiedliche Aufgaben:

| Datei | Aufgabe |
|---|---|
| `file_names_2024C.py` | **Welche Samples** werden eingelesen? |
| `channel_selection.py` | **Welche Ereignisse** aus diesen Samples werden verwendet? |
| `tauid_measurement_binning.py` | In welche Kategorien und Histogramme werden sie eingeordnet? |

**Für das Binning ist die Ereignisauswahl wichtig**, weil die Bin-Grenzen aus den ausgewählten Daten berechnet werden.

Für eure 2024C-Produktion muss `channel_selection.py` deshalb die passenden Trigger und Auswahlbedingungen für 2024 kennen. Bisher enthält sie dafür nur die Run-2-Zweige.

> aber brauche ich das für binning ??

**Ja, für die Binning-Berechnung in diesem Tool brauchst du sie.** Das Programm bestimmt die Bin-Grenzen aus den Datenereignissen, die eure Auswahl bestehen:

```text
Daten-Ntuples
    → channel_selection: passende Ereignisse auswählen
    → Kategorie auswählen, z. B. DM0_PT20_40
    → m_vis-Werte dieser Ereignisse betrachten
    → Bin-Grenzen berechnen
```

In [build_binning.py](./smhtt_ul/gof/build_binning.py:456) wird dafür `get_analysis_units(...)` aufgerufen. Diese Funktion verwendet `channel_selection.py`.

**Warum schon hier?** Die Bin-Grenzen sollen zur Verteilung der Ereignisse passen, die ihr später tatsächlich histogrammiert. Ohne dieselbe Auswahl würdest du die Grenzen aus einer anderen Ereignismenge bestimmen.

Für eure datenbasierte Binning-Berechnung muss deshalb die **2024-Auswahl** vorhanden sein. Fest vorgegebene Grenzen wie „alle 5 GeV ein Bin“ könntest du dagegen auch ohne diese Berechnung festlegen.

> und was muss ich da ändern ? gibt es da upstream in einem andeen branch was

<details><summary>3 previous messages</summary>

> Ich prüfe die Remotes und Branches des Repositories und suche upstream nach einer vorhandenen Run-3-/2024-Selektion. Danach zeige ich dir, welcher Abschnitt in `channel_selection.py` für euren Binning-Aufruf relevant ist. Ich ändere nichts.
>
> <details><summary>Explored 2 files, a search, ran a command</summary>
>
> <details><summary>Explored 2 files, a search</summary>
>
> - Read `./.git/config`
> - Read `./.gitmodules`
> - Searched for `github.com|TauAnalysis-CROWN|IsoMu24|isomu24|trg_single_mu24|2024` in `ntuple_comparison.py`
>
> </details>
>
> - Ran `git -c safe.directory=/home/sebastian/mnt/work/Embedding/SMHTT_UL/smhtt_ul remote -v; git -c safe.directory=/home/sebastian/mnt/work/Embedding/SMHTT_UL/smhtt_ul branch -a; git -c safe.directory=/home/sebastian/mnt/work/Embedding/SMHTT_UL/smhtt_ul log -1 --format='%h %s'; nl -ba config/shapes/channel_selection.py | sed -n '1,82p'; nl -ba config/shapes/channel_selection.py | sed -n '274,360p'; nl -ba gof/build_binning.py | sed -n '451,474p'`
>
> </details>
>
> <details><summary>Ran a command, searched the web</summary>
>
> Searched the web for `https://api.github.com/repos/KIT-CMS/smhtt_ul/branches?per_page=100`
>
> - Ran `git -c safe.directory=/home/sebastian/mnt/work/Embedding/SMHTT_UL/smhtt_ul show -s --format='%H %cI %s' origin/run3_2024; git -c safe.directory=/home/sebastian/mnt/work/Embedding/SMHTT_UL/smhtt_ul show origin/run3_2024:config/shapes/channel_selection.py`
>
> Searched the web for `site:github.com/KIT-CMS/smhtt_ul "run3_2024" "channel_selection" ...`
>
> </details>
</details>

**Ja: Im lokal gespeicherten Branch `origin/run3_2024` gibt es bereits einen Run-3-Triggerblock für `mt`.** Dort wird verwendet:

```python
(pt_2 > 20) && (pt_1 > 26) && (trg_single_mu24 > 0.5)
```

Quelle ist der gespeicherte Stand [`77af7d0` vom 14. Juli 2026](https://github.com/KIT-CMS/smhtt_ul/blob/77af7d0dcba0e14f122e0d6e398a4f5253c4a6ed/config/shapes/channel_selection.py#L87). Den aktuellen GitHub-Stand konnte ich nicht live abrufen.

Du kannst die Branch-Datei ansehen, ohne deinen Branch zu wechseln:

```bash
git show origin/run3_2024:config/shapes/channel_selection.py
```

**Die ganze Datei würde ich nicht übernehmen:** Sie unterstützt euren speziellen Modus `TauID_ES` noch nicht und enthält andere allgemeine Schnitte, etwa Tau-\(p_T>25\) GeV und `mt_1 < 60`.

Für euren bestehenden Code wäre stattdessen dieser zusätzliche Zweig die Vorlage:

```python
elif era == "2024":
    cuts["trg_selection"] = """(
        (pt_2 > 20) &&
        (pt_1 > 26) &&
        (trg_single_mu24 > 0.5)
    )"""
```

Er gehört jeweils **vor das abschließende `else`, das die unbekannte Ära meldet**, an zwei Stellen:

1. **Für `BINNING`:** im Abschnitt
   `if special in ["TauID", "TauID_ES"]:` → `if channel == "mt":`
   [ab Zeile 290](./smhtt_ul/config/shapes/channel_selection.py:290).

2. **Für die spätere Histogrammproduktion `CONTROL`:** im Abschnitt
   `if special is None:` → `if "mt" in channel:`
   [ab Zeile 44](./smhtt_ul/config/shapes/channel_selection.py:44).

Damit verwenden beide Schritte dieselbe Trigger-/\(p_T\)-Auswahl.

**Noch zu bestätigen sind der Zweigname `trg_single_mu24` in euren CROWN-Ntuples und die vereinbarte Myon-Schwelle von 26 GeV.** Upstream liefert dafür eine Vorlage; aus eurer Sampleliste allein lassen sich diese beiden Angaben nicht ablesen. Ich habe nichts geändert.

> dann füge das ein

<details><summary>3 previous messages</summary>

> Ich füge den 2024-Zweig an beiden `mt`-Stellen ein: für `BINNING` mit `TauID_ES` und für `CONTROL`. Anschließend prüfe ich die Python-Syntax.
>
> <details><summary>Edited a file, explored a file</summary>
>
> <details><summary>Explored a file</summary>
>
> - Read `./config/shapes/channel_selection.py`
>
> </details>
>
> - Wrote `./smhtt_ul/config/shapes/channel_selection.py` (+13 -1)
>
> </details>
>
> <details><summary>Ran 2 commands</summary>
>
> - Ran `python3 -B - <<'PY'
> from pathlib import Path
> path = Path('config/shapes/channel_selection.py')
> compile(path.read_text(), str(path), 'exec')
> print('Python-Syntax OK')
> PY
> rg -n -A 6 -B 2 'elif era == "2024"' config/shapes/channel_selection.py`
> - Ran `git -c safe.directory=/home/sebastian/mnt/work/Embedding/SMHTT_UL/smhtt_ul -c core.fsmonitor=false --no-pager diff --no-ext-diff -- config/shapes/channel_selection.py`
>
> </details>
</details>

In [channel_selection.py](./smhtt_ul/config/shapes/channel_selection.py:74) an beiden `mt`-Stellen eingefügt: für `CONTROL` und `TauID`/`TauID_ES` einschließlich `BINNING`.

Die 2024-Auswahl verlangt:

```text
pt_2 > 20
pt_1 > 26
trg_single_mu24 > 0.5
```

**Python-Syntaxprüfung bestanden.** Ein Test gegen eure Ntuples steht noch aus.

> was davon braucht mein binning und warum

**Dein Binning verwendet den zweiten neuen 2024-Block**, im Abschnitt:

```python
if special in ["TauID", "TauID_ES"]:
    if channel == "mt":
```

Denn `build_binning.py` ruft die Auswahl mit `special="TauID_ES"` auf. Der obere, allgemeine `mt`-Block wird später für `CONTROL` verwendet.

Die drei neuen Bedingungen bedeuten im `mt`-Kanal:

| Bedingung | Was wird ausgewählt? | Warum? |
|---|---|---|
| `pt_2 > 20` | Taukandidat mit \(p_T>20\) GeV | Legt die untere Tau-\(p_T\)-Grenze der untersuchten Ereignisse fest. |
| `pt_1 > 26` | Myon mit \(p_T>26\) GeV | Offline-Schwelle aus der übernommenen Upstream-Triggerauswahl, oberhalb der nominellen 24-GeV-Triggerschwelle. |
| `trg_single_mu24 > 0.5` | Ereignisse mit erfüllter Single-Muon-24-Triggeranforderung | Wählt die zur Triggerselektion gehörenden Ereignisse aus. |

Zusätzlich gelten die gemeinsamen Bedingungen davor, beispielsweise TauID-Working-Points, Myonisolation und entgegengesetzte Ladungen.

**Diese Bedingungen bestimmen, welche Ereignisse zur Binning-Berechnung beitragen.** Anschließend betrachtet das Programm deren `m_vis`-Werte und berechnet daraus die Bin-Grenzen.

Die Auswahl ist wichtig, weil ihr später dieselbe Ereignismenge histogrammieren wollt. Die Bedingungen sind also **Ereignisschnitte**, nicht selbst die Grenzen der `m_vis`-Bins.

> wieso ruft build binning das auf

**Damit das Binning dieselbe Ereignisauswahl verwendet wie eure TauID-Auswertung.** Die Bin-Grenzen sollen zur später histogrammierten Verteilung passen.

`build_binning.py` verwendet dafür eine vorhandene Hilfsfunktion:

```text
build_binning.py
    → get_analysis_units(..., "TauID_ES", ...)
    → channel_selection(..., special="TauID_ES")
    → Auswahlbedingungen für die Ereignisse
```

`get_analysis_units()` verbindet Samples mit Auswahlbedingungen. Anschließend nimmt `build_binning.py` daraus die **Datenauswahl**, ergänzt den jeweiligen Kategorie-Schnitt und liest die ausgewählten `m_vis`-Werte.

Aus diesen Werten berechnet es die Bin-Grenzen.

**`"TauID_ES"` ist hier ein Schalter für den Auswahlzweig.** Dieser Funktionsaufruf startet weder einen TauID-Fit noch einen Energieskalen-Scan.

Dass die Hilfsfunktion aus `produce_shapes_tauid_es.py` importiert wird, bedeutet ebenfalls nicht, dass dessen komplette Histogrammproduktion ausgeführt wird. Das Binning nutzt lediglich die dort definierte Funktion.

> aber wo steht das in meinem binning aufruf

**Im Shell-Aufruf steht `"TauID_ES"` nicht. Es ist direkt in [build_binning.py](./smhtt_ul/gof/build_binning.py:456) fest eingetragen:**

```python
get_analysis_units(
    channel,
    era,
    nominals[era]["datasets"][channel],
    [set_dummy_categorization()],
    "TauID_ES",
    False,
    args.wp_vsjet,
    args.wp_vsele,
    args.wp_vsmu,
)
```

**Das fünfte Argument `"TauID_ES"`** wird dem Parameter `special_analysis` zugewiesen. Die Hilfsfunktion reicht es anschließend an `channel_selection()` weiter.

Dein Shell-Aufruf startet also `build_binning.py`; **das Python-Programm selbst wählt intern die TauID_ES-Ereignisauswahl aus.** Du musst dafür keinen zusätzlichen Schalter im Shell-Aufruf angeben.

> Prüfe genau was ich jetzt für den Binning step meiner 2024 Daten noch überarbeiten muss

<details><summary>7 previous messages</summary>

> Ich prüfe den aktuellen Stand vom Shell-Aufruf über das Einlesen der Ntuples und die 2024-Auswahl bis zur erzeugten Binning-Datei. Ich ändere dabei nichts und trenne konkrete Laufzeitprobleme von noch offenen Physikeinstellungen.
>
> <details><summary>Explored 7 files, a list</summary>
>
> - Read `./gof/build_binning.py`
> - Read `./config/shapes/tauid_measurement_binning.py`
> - Read `./utils/setup_root.sh`
> - Listed files
> - Read `./smhtt_ul/make_sfs_18.sh`
> - Read `./smhtt_ul/utils/setup_ul_samples.sh`
> - Read `./smhtt_ul/tau_id_es_measurement/emb_tau_id_sfs_ul.sh`
> - Read `./smhtt_ul/gof/build_binning.py`
>
> </details>
>
> <details><summary>Explored 2 files, ran 3 commands</summary>
>
> <details><summary>Explored 2 files</summary>
>
> - Read `./shapes/produce_shapes_tauid_es.py`
> - Read `./config/shapes/process_selection.py`
>
> </details>
>
> - Ran `nl -ba config/shapes/channel_selection.py | sed -n '1,18p'; nl -ba config/shapes/channel_selection.py | sed -n '278,341p'; nl -ba ntuple_processor/utils/__init__.py; nl -ba ntuple_processor/utils/_booking.py | sed -n '80,220p'; nl -ba ntuple_processor/__init__.py | sed -n '1,100p'; nl -ba config/logging_setup_configs.py | sed -n '1,110p'; rg --files config/gof_binning; command -v python3 root gfal-ls xrdfs`
>
> - Ran `python3 -B - <<'PY'
> import ast
> import importlib.util
> from pathlib import Path
> paths = ['make_sfs_18.sh', 'tau_id_es_measurement/emb_tau_id_sfs_ul.sh', 'gof/build_binning.py', 'config/shapes/channel_selection.py', 'config/shapes/tauid_measurement_binning.py', 'config/shapes/file_names_2024C_revised.py']
> for name in paths:
>     if name.endswith('.py'):
>         ast.parse(Path(name).read_text(), filename=name)
>         print('Syntax OK:', name)
> for name in ['ROOT', 'XRootD', 'uproot', 'numpy', 'yaml', 'rich']:
>     print('Module available:', name, importlib.util.find_spec(name) is not None)
> PY
> bash -n make_sfs_18.sh
> bash -n tau_id_es_measurement/emb_tau_id_sfs_ul.sh`
>
> - Ran `rg -n 'WarnDict|from ntuple_processor|import ROOT|XRootD' config/shapes/category_selection.py config/shapes/gof_binning.py config/shapes/signal_variations.py config/shapes/variations.py shapes/utils.py ntuple_processor/utils/_booking.py ntuple_processor/utils/_variations.py ntuple_processor/booking.py; nl -ba ntuple_processor/utils/_booking.py | sed -n '1,86p'; nl -ba ntuple_processor/booking.py | sed -n '1,45p'; nl -ba ntuple_processor/booking.py | sed -n '119,132p'; nl -ba ntuple_processor/variations.py | sed -n '1,85p'; git -c safe.directory=/home/sebastian/mnt/work/Embedding/SMHTT_UL/smhtt_ul ls-tree HEAD ntuple_processor; git -C ntuple_processor -c safe.directory=/home/sebastian/mnt/work/Embedding/SMHTT_UL/smhtt_ul/ntuple_processor rev-parse HEAD`
>
> </details>
>
> Mehrere frühere Punkte sind inzwischen korrigiert: der `mt`-Tag, der 2024-Sampleimport, die `/store/...`-Pfade und der neue Triggerzweig. Drei Probleme bleiben: Die Kategorienliste enthält auskommentierte Kategorien, die Selektion passt nicht zur lokalen `ntuple_processor`-Schnittstelle, und der Binning-Code initialisiert weiterhin Embedding und MC, obwohl er die Grenzen nur aus Daten berechnet.
>
> <details><summary>Ran a command</summary>
>
> - Ran `python3 -B - <<'PY'
> import argparse
> import ast
> import logging
> import runpy
> import sys
> from pathlib import Path
>
> source = Path('gof/build_binning.py').read_text()
> tree = ast.parse(source)
> parser_fn = next(node for node in tree.body if isinstance(node, ast.FunctionDef) and node.name == 'parse_arguments')
> namespace = {'argparse': argparse}
> exec(compile(ast.Module(body=[parser_fn], type_ignores=[]), 'gof/build_binning.py', 'exec'), namespace)
> sys.argv = ['build_binning.py', '--channel', 'mt', '--era', '2024', '--directory', '/store/user/skaiser/CROWN/ntuples/tauid_2024C_mt_all_revised_v1/CROWNRun/', '--tag', 'First_try_Run3_2024C', '--wp-vsjet', 'Tight', '--wp-vse', 'VVLoose', '--wp-vsmu', 'Tight', '--variables', 'm_vis', '--mt-friend-directory', '/store/user/skaiser/CROWN/ntuples/tauid_2024C_mt_all_revised_v1/CROWNFriends/xsec/', '--output-folder', 'config/gof_binning', '--DM-categories', 'DM0', 'DM1', 'DM1011', 'DM0_PT20_40', 'DM1_PT20_40', 'DM1011_PT20_40', 'DM0_PT40_200', 'DM1_PT40_200', 'DM1011_PT40_200']
> args = namespace['parse_arguments']()
> print('Current BINNING arguments accepted; --wp-vse ->', args.wp_vsele)
>
> category_tree = ast.parse(Path('config/shapes/tauid_measurement_binning.py').read_text())
> category_dict = next(node.value for node in ast.walk(category_tree) if isinstance(node, ast.Assign) and any(isinstance(target, ast.Subscript) and isinstance(target.value, ast.Name) and target.value.id == 'categories' for target in node.targets))
> active = [ast.literal_eval(key) for key in category_dict.keys]
> print('Missing requested categories:', [name for name in args.DM_categories if name not in active])
>
> classes = runpy.run_path('ntuple_processor/utils/_booking.py')
> try:
>     classes['Selection'](name='audit', cuts={'os': 'q_1*q_2<0'})
> except Exception as error:
>     print('Local Selection API with dict cuts:', type(error).__name__, str(error))
> print('Output filename: config/gof_binning/binning_2024_mt_First_try_Run3_2024C.yaml')
> PY`
>
> </details>
>
> Context compaction
>
> Source: automatic
> Status: completed
>
> <details><summary>Explored 9 files, ran a command</summary>
>
> <details><summary>Explored 7 files</summary>
>
> - Read `./smhtt_ul/gof/build_binning.py`
> - Read `./smhtt_ul/config/shapes/tauid_measurement_binning.py`
> - Read `./smhtt_ul/config/shapes/channel_selection.py`
> - Read `./smhtt_ul/tau_id_es_measurement/emb_tau_id_sfs_ul.sh`
> - Read `./smhtt_ul/ntuple_processor/utils/_booking.py`
> - Read `./smhtt_ul/config/shapes/channel_selection.py`
> - Read `./smhtt_ul/gof/build_binning.py`
>
> </details>
>
> - Ran `git status --short; nl -ba smhtt_ul/config/shapes/file_names_2024C_revised.py | sed -n '1,124p'`
>
> <details><summary>Explored 4 files</summary>
>
> - Read `./smhtt_ul/shapes/produce_shapes_tauid_es.py`
> - Read `./smhtt_ul/config/shapes/process_selection.py`
> - Read `./smhtt_ul/ntuple_processor/utils/__init__.py`
> - Read `./smhtt_ul/make_sfs_18.sh`
>
> </details>
>
> </details>
</details>

**Im aktuellen Stand sehe ich drei konkrete Probleme, die den BINNING-Schritt verhindern.** Ich habe den Aufruf und die beteiligten Python-Dateien geprüft und nichts geändert.

Bereits passend sind die Ära `2024`, der Tag `tauid_2024C_mt_all_revised_v1`, der Import von `file_names_2024C_revised` und die `/store/...`-Pfade im BINNING-Aufruf. Dieser Block verarbeitet ausdrücklich nur `mt`.

1. **Die angeforderten Kategorien müssen zur Konfiguration passen.**

   In [emb_tau_id_sfs_ul.sh:49](./smhtt_ul/tau_id_es_measurement/emb_tau_id_sfs_ul.sh:49) stehen unter anderem:
   ```bash
   all_categories=("DM0" "DM1" "DM1011" ...)
   ```
   Diese drei Kategorien sind in [tauid_measurement_binning.py:69](./smhtt_ul/config/shapes/tauid_measurement_binning.py:69) auskommentiert. Deshalb würde das Programm mit `Category DM0 not found` abbrechen.

   Für deine derzeit vorgesehenen Kontrollplots kannst du **innerhalb des BINNING-Blocks**, vor der Schleife, setzen:
   ```bash
   all_categories=("DM0_PT20_40" "Inclusive")
   ```
   Falls du alle neun ursprünglich angeforderten Kategorien brauchst, müssen stattdessen die fehlenden Definitionen wieder aktiviert werden.

2. **`channel_selection.py` passt nicht zur hier vorhandenen Bibliothek.**

   [channel_selection.py:3](./smhtt_ul/config/shapes/channel_selection.py:3) importiert `WarnDict`. Das gibt es im lokalen `ntuple_processor` nicht.

   Außerdem übergibt die Datei ihre Schnitte als Dictionary an `Selection`. Die vorhandene Bibliothek verlangt dafür eine Liste. **Nur `WarnDict` durch `dict` zu ersetzen reicht deshalb nicht.** Das habe ich separat geprüft: Es entsteht `TypeError: a list is needed`.

   Du musst entweder eine kompatible Version von `ntuple_processor` verwenden oder die Schnittstelle anpassen. Bei einer Anpassung wäre das Prinzip:
   ```python
   cuts = {}
   # bestehende Schnitte unverändert eintragen
   ```
   und beim Erzeugen der Selektion:
   ```python
   return Selection(
       name="mt",
       cuts=[(expression, name) for name, expression in cuts.items()],
   )
   ```
   Das betrifft insbesondere die Rückgabe für deine `TauID_ES`-Auswahl bei [Zeile 337](./smhtt_ul/config/shapes/channel_selection.py:337).

3. **Der Binning-Code initialisiert weiterhin Embedding und MC.**

   In [build_binning.py:451](./smhtt_ul/gof/build_binning.py:451) werden alle Samplegruppen geladen. Anschließend erzeugt `get_analysis_units()` auch deren Auswahlen und Gewichte. Erst danach wird ausschließlich `data` herausgenommen.

   Dadurch erreicht der Lauf noch nicht unterstützte 2024-Funktionen:

   - Embedding: `Embedded process selection for given era 2024 not yet implemented`
   - MC: Die Luminositätsfunktion kennt `2024` noch nicht.

   **Für diesen Binning-Schritt empfehle ich einen Datenpfad in `build_binning.py`:** nur die Samplegruppe `data` laden und daraus eine Analyseeinheit mit derselben `TauID_ES`-Selektion erstellen. Der bisherige `get_analysis_units()`-Aufruf muss dabei ersetzt werden; nur die Sampleliste zu verkleinern genügt nicht.

   Physikalisch berechnet dieser Schritt ungewichtete Quantile der ausgewählten Daten: ungefähr zehn gleich stark gefüllte `m_vis`-Bins im Bereich \(30<m_\mathrm{vis}<160\) GeV. Dafür sind MC-Luminosität, XSEC-Friends und Embedding-Gewichte nicht erforderlich.

**Zusätzlich musst du eine echte 2024C-Ntuple-Datei auf die verwendeten Zweige prüfen.** Besonders relevant sind:

```text
trg_single_mu24
id_tau_vsJet_Tight_2
id_tau_vsEle_VVLoose_2
id_tau_vsMu_Tight_VVLoose_2
```

Auch die übrigen Schnittvariablen müssen vorhanden sein. Der 2024-Zweig mit `pt_1 > 26`, `pt_2 > 20` und `trg_single_mu24 > 0.5` ist eingebaut; seine Übereinstimmung mit euren Ntuples und eurer vereinbarten Auswahl ist noch nicht nachgewiesen.

Vor einem größeren Lauf sollte außerdem das Aufräumen der temporären ROOT-Dateien ergänzt werden: [build_binning.py:229](./smhtt_ul/gof/build_binning.py:229) erstellt sie momentan dauerhaft für jede Kategorie.

Nach diesen Korrekturen lautet der Aufruf aus `smhtt_ul`:

```bash
sh make_sfs_18.sh BINNING
```

Erwartete Ausgabe ist `config/gof_binning/binning_2024_mt_First_try_Run3_2024C.yaml`. Die Syntax und einzelne Schnittstellen habe ich geprüft; einen vollständigen Lauf konnte ich hier ohne ROOT/XRootD und Zugriff auf eure Ntuples nicht testen.

> erstellt das für alle Kategorien ein unabhängiges Binning : **Die angeforderten Kategorien müssen zur Konfiguration passen.**
>
> In [emb_tau_id_sfs_ul.sh (line 49)](./smhtt_ul/tau_id_es_measurement/emb_tau_id_sfs_ul.sh:49) stehen unter anderem:
> ```
> all_categories=("DM0" "DM1" "DM1011" ...)
> ```
>
> Diese drei Kategorien sind in [tauid_measurement_binning.py (line 69)](./smhtt_ul/config/shapes/tauid_measurement_binning.py:69) auskommentiert. Deshalb würde das Programm mit `Category DM0 not found` abbrechen.
>
> Für deine derzeit vorgesehenen Kontrollplots kannst du **innerhalb des BINNING-Blocks**, vor der Schleife, setzen:
> ```
> all_categories=("DM0_PT20_40" "Inclusive")
> ```
>
> Falls du alle neun ursprünglich angeforderten Kategorien brauchst, müssen stattdessen die fehlenden Definitionen wieder aktiviert werden.

**Ja. Für jede angeforderte Kategorie berechnet das Skript eigene Bin-Grenzen aus den Daten, die deren Auswahl erfüllen.**

Bei
```bash
all_categories=("DM0_PT20_40" "Inclusive")
```
passiert Folgendes:

- **`DM0_PT20_40`:** Es werden Ereignisse mit Tau-Zerfallsmodus 0 und \(20 \leq p_T^\tau < 40\) GeV ausgewählt. Aus ihrer `m_vis`-Verteilung werden eigene Bin-Grenzen berechnet.
- **`Inclusive`:** Es werden alle Ereignisse berücksichtigt, die die gemeinsame μτ-Auswahl und den Inclusive-Schnitt erfüllen. Daraus entstehen erneut eigene Bin-Grenzen.

Diese Berechnung läuft in [build_binning.py:433](./smhtt_ul/gof/build_binning.py:433) **für jede Kategorie einzeln**. Ziel sind ungefähr zehn Bins mit jeweils ähnlich vielen Datenereignissen. Die Grenzen dürfen daher zwischen Kategorien unterschiedlich sein.

Alle Ergebnisse landen **zusammen in einer YAML-Datei**, jeweils unter dem Kategorienamen.

Dabei können sich die Ereignismengen überschneiden: Die Ereignisse aus `DM0_PT20_40` gehören auch zu `Inclusive`. Die beiden Binnings werden separat berechnet, sind statistisch aber miteinander verbunden.

**Mit dieser Liste entstehen genau zwei Binnings.** Wenn du alle neun Kategorien brauchst, müssen alle neun angefordert werden und ihre Definitionen aktiv sein.

> Dann mach das auskommentieren rückgängig

<details><summary>5 previous messages</summary>

> Ich aktiviere die auskommentierten Kategorien `DM0`, `DM1`, `DM10`, `DM11` und `DM1011` wieder und prüfe anschließend die Python-Syntax.
>
> <details><summary>Explored a file, a list</summary>
>
> - Listed files in `.`
> - Read `./config/shapes/tauid_measurement_binning.py`
>
> </details>
>
> Nee nur die aus der all categories liste
>
> Dann aktiviere ich nur `DM0`, `DM1` und `DM1011` aus deiner `all_categories`-Liste.
>
> <details><summary>Edited a file, ran 2 commands</summary>
>
> - Wrote `./smhtt_ul/config/shapes/tauid_measurement_binning.py` (+18 -18)
> - Ran `python3 - <<'PY'
> import ast
> from pathlib import Path
> path = Path('config/shapes/tauid_measurement_binning.py')
> source = path.read_text()
> module = ast.parse(source, filename=str(path))
> category_dict = next(node.value for node in ast.walk(module) if isinstance(node, ast.Assign) and any(isinstance(target, ast.Subscript) and isinstance(target.value, ast.Name) and target.value.id == 'categories' for target in node.targets) and isinstance(node.value, ast.Dict))
> active = {ast.literal_eval(key) for key in category_dict.keys}
> requested = {'DM0', 'DM1', 'DM1011', 'DM0_PT20_40', 'DM1_PT20_40', 'DM1011_PT20_40', 'DM0_PT40_200', 'DM1_PT40_200', 'DM1011_PT40_200'}
> assert requested <= active, requested - active
> assert 'DM10' not in active and 'DM11' not in active
> print('Python-Syntax gültig; alle neun angeforderten Kategorien aktiv; DM10 und DM11 bleiben auskommentiert.')
> PY`
> - Ran `git status --short; nl -ba config/shapes/tauid_measurement_binning.py | sed -n '1,205p'`
>
> </details>
</details>

In [tauid_measurement_binning.py:69](./smhtt_ul/config/shapes/tauid_measurement_binning.py:69) sind jetzt nur `DM0`, `DM1` und `DM1011` wieder aktiviert.

Damit sind alle neun Kategorien aus `all_categories` definiert. Python-Syntax geprüft.

> das kann ich doch ignorieren oder : **`channel_selection.py` passt nicht zur hier vorhandenen Bibliothek.**
>
> [channel_selection.py (line 3)](./smhtt_ul/config/shapes/channel_selection.py:3) importiert `WarnDict`. Das gibt es im lokalen `ntuple_processor` nicht.
>
> Außerdem übergibt die Datei ihre Schnitte als Dictionary an `Selection`. Die vorhandene Bibliothek verlangt dafür eine Liste. **Nur `WarnDict` durch `dict` zu ersetzen reicht deshalb nicht.** Das habe ich separat geprüft: Es entsteht `TypeError: a list is needed`.
>
> Du musst entweder eine kompatible Version von `ntuple_processor` verwenden oder die Schnittstelle anpassen. Bei einer Anpassung wäre das Prinzip:
> ```ini
> cuts = {}
> # bestehende Schnitte unverändert eintragen
> ```
>
> und beim Erzeugen der Selektion:
> ```kotlin
> return Selection(
>     name="mt",
>     cuts=[(expression, name) for name, expression in cuts.items()],
> )
> ```
>
> Das betrifft insbesondere die Rückgabe für deine `TauID_ES`-Auswahl bei [Zeile 337 (line 337)](./smhtt_ul/config/shapes/channel_selection.py:337).

**Nur wenn auf deinem Ausführungsserver eine kompatible Version von `ntuple_processor` geladen wird.** Meine Feststellung bezieht sich auf den hier sichtbaren Checkout.

Mit dieser Version würde BINNING abbrechen:

- Fehlendes `WarnDict` → `ImportError` beim Laden von `channel_selection.py`.
- Dictionary als `cuts` → `TypeError` beim Erzeugen der Selektion.

Prüfe deshalb auf deinem Server, **in derselben Umgebung wie für BINNING**, aus dem Verzeichnis `smhtt_ul`:

```bash
python3 - <<'PY'
import ntuple_processor.utils as utils
print("Geladene Bibliothek:", utils.__file__)

from ntuple_processor.utils import Selection, WarnDict
cuts = WarnDict()
cuts["test"] = "1"
Selection(name="test", cuts=cuts)
print("Schnittstelle passt.")
PY
```

**Wenn „Schnittstelle passt.“ erscheint, brauchst du dafür nichts anzupassen.** Bei einem Fehler müssen wir die Bibliotheksversion oder die Schnittstelle korrigieren.

> bash-5.1$ python3 - <<'PY'
> import ntuple_processor.utils as utils
> print("Geladene Bibliothek:", utils.__file__)
>
> from ntuple_processor.utils import Selection, WarnDict
> cuts = WarnDict()
> cuts["test"] = "1"
> Selection(name="test", cuts=cuts)
> print("Schnittstelle passt.")
> PY
> Traceback (most recent call last):
>   File "<stdin>", line 1, in <module>
>   File "/work/skaiser/Embedding/SMHTT_UL/smhtt_ul/ntuple_processor/__init__.py", line 1, in <module>
>     from .booking import Histogram
>   File "/work/skaiser/Embedding/SMHTT_UL/smhtt_ul/ntuple_processor/booking.py", line 11, in <module>
>     from ROOT import gROOT
> ModuleNotFoundError: No module named 'ROOT'

<details><summary>2 previous messages</summary>

> Der Test erreicht `WarnDict` noch gar nicht: Python findet ROOT nicht. Ich prüfe kurz, wie euer Skript die ROOT-Umgebung lädt.
>
> <details><summary>Explored a file</summary>
>
> - Read `./utils/setup_root.sh`
>
> </details>
</details>

**Dein aktuelles Python findet ROOT nicht.** Der Test konnte die `WarnDict`-Schnittstelle deshalb noch nicht prüfen.

Führe aus dem Verzeichnis `smhtt_ul` zuerst das Setup aus und danach den Test:

```bash
source utils/setup_root.sh

python3 - <<'PY'
import ROOT
print("ROOT geladen:", ROOT.gROOT.GetVersion())

import ntuple_processor.utils as utils
print("Geladene Bibliothek:", utils.__file__)

from ntuple_processor.utils import Selection, WarnDict
cuts = WarnDict()
cuts["test"] = "1"
Selection(name="test", cuts=cuts)
print("Schnittstelle passt.")
PY
```

Dass dein vorheriger XSEC-Aufruf ROOT geladen hat, gilt nur für den damals gestarteten Skriptprozess. Für diesen direkten Python-Aufruf musst du das Setup auch **in deiner aktuellen Terminal-Shell** laden.

> das WarnDict ignorieren wir erstmal, was macht das überhaupt und wofür brauchen wir das ?

<details><summary>4 previous messages</summary>

> Ich schaue nach, wie `WarnDict` hier verwendet wird und welche Aufgabe es beim Zusammenstellen der Schnitte hat.
>
> <details><summary>Explored a search, ran 2 commands, searched the web</summary>
>
> <details><summary>Explored a search</summary>
>
> - Searched for `WarnDict|cuts\[` in `channel_selection.py`
>
> </details>
>
> - Ran `rg -n 'class WarnDict|WarnDict' config gof ntuple_processor shapes README* .gitmodules`
>
> - Ran `cat .gitmodules; git -C ntuple_processor remote -v`
>
> Searched the web for `"WarnDict" "ntuple_processor" ...`
>
> </details>
>
> <details><summary>Searched the web</summary>
>
> Searched the web for `https://raw.githubusercontent.com/KIT-CMS/ntuple_processor/master/utils/_booking.py`
>
> </details>
>
> Hier sammelt `WarnDict` die Schnitte unter Namen wie `os` und `muon_iso`. Die konkrete Implementierung fehlt im Checkout; eine zusätzliche Warnung beim Überschreiben von Einträgen kann ich deshalb bisher nicht bestätigen.
</details>

**`WarnDict` wird hier als Sammlung benannter Auswahlbedingungen benutzt.** In [channel_selection.py:11](./smhtt_ul/config/shapes/channel_selection.py:11) steht beispielsweise:

```python
cuts = WarnDict()
cuts["os"] = "((q_1 * q_2) < 0)"
cuts["muon_iso"] = "(iso_1 < 0.15)"
```

Jeder Eintrag besteht aus:

- **Name:** etwa `os` zur Identifikation des Schnitts.
- **Bedingung:** etwa entgegengesetzte Ladungen von Myon und Tau.

Anschließend wird diese Sammlung an `Selection` übergeben. Beim Einlesen werden die Bedingungen mit **UND** verknüpft: Ein Ereignis muss alle Schnitte erfüllen, um berücksichtigt zu werden.

**Für dein Binning bestimmt diese Auswahl, welche Datenereignisse zur Berechnung der Bin-Grenzen beitragen.** Die physikalische Bedeutung steckt in den Bedingungen, die `WarnDict` speichert.

Der Zusatz „Warn“ deutet auf einen Schutz beim Überschreiben gleichnamiger Einträge hin. Beispielsweise könnte eine zweite Zuweisung an `cuts["os"]` eine Warnung auslösen. **Diese zusätzliche Warnfunktion kann ich ohne die fehlende Implementierung nicht sicher bestätigen.** Die Verwendung als Sammlung der Schnitte ist im Code eindeutig.

> was heißt nicht eindeutig

Ich meine: **Ich sehe, wie `WarnDict` benutzt wird, aber seine Implementierung fehlt hier.**

Deshalb kann ich sicher sagen:

- Es sammelt die benannten Schnitte wie `os`, `muon_iso` und `trg_selection`.
- Diese Schnitte bestimmen später die Ereignisauswahl.

**Ungeklärt ist nur die zusätzliche Warnfunktion:** Warnt es beispielsweise, wenn ein vorhandener Schnitt überschrieben wird? Das war meine Vermutung aufgrund des Namens.

Die Auswahlbedingungen selbst sind im Code eindeutig definiert.

> Okay dann ignorieren wir das erstmal, was ist das Problem hier, ich check es nicht : **Der Binning-Code initialisiert weiterhin Embedding und MC.**
>
> In [build_binning.py (line 451)](./smhtt_ul/gof/build_binning.py:451) werden alle Samplegruppen geladen. Anschließend erzeugt `get_analysis_units()` auch deren Auswahlen und Gewichte. Erst danach wird ausschließlich `data` herausgenommen.
>
> Dadurch erreicht der Lauf noch nicht unterstützte 2024-Funktionen:
>
> - Embedding: `Embedded process selection for given era 2024 not yet implemented`
> - MC: Die Luminositätsfunktion kennt `2024` noch nicht.
>
> **Für diesen Binning-Schritt empfehle ich einen Datenpfad in `build_binning.py`:** nur die Samplegruppe `data` laden und daraus eine Analyseeinheit mit derselben `TauID_ES`-Selektion erstellen. Der bisherige `get_analysis_units()`-Aufruf muss dabei ersetzt werden; nur die Sampleliste zu verkleinern genügt nicht.
>
> Physikalisch berechnet dieser Schritt ungewichtete Quantile der ausgewählten Daten: ungefähr zehn gleich stark gefüllte `m_vis`-Bins im Bereich \\(30\<m\_\mathrm{vis}<160\\) GeV. Dafür sind MC-Luminosität, XSEC-Friends und Embedding-Gewichte nicht erforderlich.

**Das Problem ist die Reihenfolge: Das Skript bereitet Embedding und MC vor, bevor es die Bin-Grenzen aus den Daten berechnet. Bei dieser Vorbereitung scheitert es an fehlenden 2024-Einstellungen.**

Der Ablauf ist aktuell:

```text
Daten, Embedding und MC laden
             ↓
Auswahlen und Gewichte für alle vorbereiten
             ↓
Nur die Daten für das Binning auswählen
             ↓
Bin-Grenzen berechnen
```

**„Vorbereiten“ bedeutet hier:** Für jeden Prozess wird zusammengestellt, welche Ereignisse ausgewählt und mit welchen Gewichten sie berücksichtigt werden sollen.

Dabei fragt das Programm beispielsweise:

- Für Embedding: Welche Korrekturgewichte gelten für 2024?
- Für MC: Mit welcher Luminosität soll 2024 normiert werden?

Diese Fälle sind noch nicht implementiert. Das Programm bricht deshalb ab, **bevor es überhaupt zur Berechnung der Bin-Grenzen kommt**.

Für diesen Schritt reicht folgender Ablauf:

```text
Daten laden
     ↓
Deine μτ-Auswahl und den jeweiligen Kategorie-Schnitt anwenden
     ↓
m_vis-Werte der ausgewählten Ereignisse nehmen
     ↓
Grenzen für ungefähr zehn gleich stark gefüllte Bins berechnen
```

Die vorgeschlagene Änderung würde genau diesen Ablauf ermöglichen.

**MC und Embedding brauchst du anschließend für die Histogramme und den Vergleich mit Daten.** Dabei werden dieselben zuvor bestimmten Bin-Grenzen für alle Prozesse verwendet. Ihre Gewichte müssen erst für diesen späteren Schritt vollständig eingerichtet sein.

> Bricht das Skript wirklich ab oder was passiert ? WIe ist es für 2018 implementiert ?

<details><summary>5 previous messages</summary>

> Ich prüfe die Stellen, an denen Python für 2024 abbricht, und die vorhandenen 2018-Gewichte. Dabei unterscheide ich zwischen dem Python-Aufruf und dem äußeren Shellskript.
>
> <details><summary>Explored 15 files, 3 searches</summary>
>
> - Read `./config/shapes/process_selection.py`
> - Searched for `def ZTT_embedded|def DY|def get_analysis_units|set -|trap|2018|TauID_ES` in `process_selection.py`
> - Read `./shapes/produce_shapes_tauid_es.py`
> - Read `./gof/build_binning.py`
> - Read `./config/shapes/process_selection.py`
> - Read `./config/shapes/process_selection.py`
> - Read `./config/shapes/selection.py`
> - Read `./gof/build_binning.py`
> - Searched for `def add_process|def get_nominal_datasets` in `utils.py`
> - Read `./tau_id_es_measurement/emb_tau_id_sfs_ul.sh`
> - Read `./tau_id_es_measurement/emb_tau_id_sfs_ul.sh`
> - Read `./make_sfs_18.sh`
> - Read `./shapes/produce_shapes_tauid_es.py`
> - Read `./config/shapes/__init__.py`
> - Read `./shapes/utils.py`
> - Searched for `^ZTT_embedded|^DY =|^TT =|^ST =|^VV =|^W =` in `process_selection.py`
> - Read `./config/shapes/process_selection.py`
> - Read `./shapes/produce_shapes_tauid_es.py`
>
> </details>
>
> <details><summary>Explored 2 files</summary>
>
> - Read `./utils/setup_ul_samples.sh`
> - Read `./tau_id_es_measurement/emb_tau_id_sfs_ul.sh`
>
> </details>
>
> Die Fehlerstellen sind eindeutig: Für 2024 wirft die Embedding-Vorbereitung eine Ausnahme, die im Binning-Code nicht abgefangen wird. Für 2018 sind die entsprechenden Gewichte definiert. Außerdem aktiviert `setup_ul_samples.sh` mit `set -e` den Abbruch des Shellskripts bei einem fehlgeschlagenen Python-Aufruf.
>
> <details><summary>Ran a command</summary>
>
> - Ran `python3 - <<'PY'
> import ast
> from pathlib import Path
> source = Path('config/shapes/process_selection.py').read_text()
> module = ast.parse(source)
> names = {'lumi_weight', 'prefiring_weight', 'MC_base_process_selection', 'ZTT_embedded_process_selection'}
> functions = ast.Module(body=[node for node in module.body if isinstance(node, ast.FunctionDef) and node.name in names], type_ignores=[])
> class Selection:
>     def __init__(self, name, cuts=None, weights=None):
>         self.name = name
>         self.weights = weights or []
> namespace = {'Selection': Selection}
> exec(compile(functions, '<isolated process functions>', 'exec'), namespace)
> for era in ['2018', '2024']:
>     for name in ['ZTT_embedded_process_selection', 'MC_base_process_selection']:
>         try:
>             result = namespace[name](channel='mt', era=era, apply_wps=False)
>             print(era, name, 'OK:', len(result.weights), 'weight expressions')
>         except Exception as exc:
>             print(era, name, type(exc).__name__ + ':', str(exc))
> PY`
>
> </details>
</details>

**Ja, der Python-Binninglauf bricht an dieser Stelle wirklich ab.** Für 2024 steht in [process_selection.py:572](./smhtt_ul/config/shapes/process_selection.py:572):

```python
raise ValueError(
    f"Embedded process selection for given era {era} not yet implemented"
)
```

`raise` löst einen Fehler aus. Dieser wird beim Erzeugen der Analyseeinheiten nicht abgefangen. Deshalb endet Python mit einem Traceback und Fehlerstatus 1. Die Berechnung der Bin-Grenzen und das Schreiben der YAML-Datei werden nicht erreicht.

Auch das äußere Shellskript ist auf Abbruch eingestellt: [setup_ul_samples.sh:2](./smhtt_ul/utils/setup_ul_samples.sh:2) aktiviert `set -e`. Dein Terminal bleibt dabei geöffnet.

**Für 2018 ist derselbe Ablauf vorgesehen, aber die benötigten Definitionen existieren:**

| Vorbereitung | Implementierung für 2018 |
|---|---|
| Embedding | Eigener `elif era == "2018"`-Zweig mit Embedding-, Myon-ID-, Isolations- und Triggergewichten |
| MC-Luminosität | Im Code auf **59,56 fb⁻¹** gesetzt |
| MC-Trigger | Eigene Kombination der Gewichte für die Myon-Trigger |

Den Embedding-Zweig findest du in [process_selection.py:535](./smhtt_ul/config/shapes/process_selection.py:535), die Luminosität bei [Zeile 56](./smhtt_ul/config/shapes/process_selection.py:56).

**2018 bereitet also ebenfalls Daten, Embedding und MC vor und nimmt danach nur die Daten für das Binning.** Die Vorbereitung kommt dort über diese Stellen hinweg, weil die Jahresdefinitionen vorhanden sind.

Ich habe diese beiden Vorbereitungsfunktionen isoliert ausgeführt:

```text
2018 Embedding → Gewichtsliste erzeugt
2018 MC        → Gewichtsliste erzeugt
2024 Embedding → ValueError
2024 MC        → ValueError
```

Im tatsächlichen Ablauf wird zuerst Embedding vorbereitet. Daher würde dessen Fehler zuerst auftreten; die fehlende MC-Luminosität wäre das nächste Problem nach dessen Behebung. Ein vollständiger Lauf auf euren Ntuples war dieser isolierte Test nicht.

> Ja dann bauen wir das doch für 2024 oder ? Ich kenne die luminosität

<details><summary>11 previous messages</summary>

> Ja, wir können die 2024-Unterstützung ergänzen. Ich prüfe dafür die Embedding- und MC-Gewichte im aktuellen Code und in den vorhandenen Run-3-Branches.
>
> Welche integrierte Luminosität gilt für eure verwendeten 2024C-Daten? Bitte gib den Wert mit Einheit an, zum Beispiel in fb⁻¹ oder pb⁻¹.
>
> <details><summary>Explored a file, 4 searches, 11 lists, ran a command</summary>
>
> <details><summary>Explored a file</summary>
>
> - Read `./config/shapes/process_selection.py`
>
> </details>
>
> - Ran `ls -d /home/sebastian/mnt/work/Embedding/*/; cat ntuple_processor/.git; sed -n '1,110p' config/shapes/file_names_2024C_revised.py`
>
> <details><summary>Explored 2 files, 4 searches, 11 lists</summary>
>
> - Read `./config/shapes/process_selection.py`
> - Read `./config/shapes/process_selection.py`
> - Searched for `2024|Run3|emb_genweight|emb_idsel_wgt|trg_wgt_single_mu24` in `shapes`
> - Searched for `luminosity|lumi|2024C|emb_genweight|emb_triggersel_wgt` in `leading_subleading_muon_pt_isomu24_drmatched.py`
> - Listed files in `KingMaker`
> - Listed files in `Crown`
> - Listed files in `Kingmaker_tauID`
> - Searched for `INTEGRATED_LUMINOSITY|emb_genweight|emb_idsel_wgt|emb_triggersel_wgt|iso_wgt_mu|trg_wgt_single_mu24` in `leading_subleading_muon_pt_isomu24_drmatched.py`
> - Listed files in `KingMaker`
> - Listed files in `analysis_configurations`
> - Listed files in `tauembedding`
> - Listed files in `tauid`
> - Listed files in `tauembedding_tagandprobe`
> - Listed files
> - Listed files in `tau`
> - Listed files in `tauid_2024C_mt_all_revised_v1`
> - Searched for `tauembedding|tauid` in `lawluigi_configs`
>
> </details>
>
> </details>
>
> Neben der Luminosität fehlen für 2024 auch der Embedding-Zweig, die Myon-Triggergewichtung und ein Eintrag in der DY-Normierung. Ich prüfe gerade die Einstellungen eurer `all_revised_v1`-Produktion, damit die neuen Zweige zu euren Ntuples passen.
>
> <details><summary>Explored 2 searches, a list</summary>
>
> - Listed files in `crownlib_41cd4a645ee6a75c`
> - Searched for `trigger|weight|mt|embedding` in `MT_PRODUKTION_STATUS.md`
> - Searched for `emb_genweight|emb_idsel_wgt|emb_triggersel_wgt|iso_wgt_mu_1|id_wgt_mu_1|trg_wgt_single_mu24|gen_match_1|negative_events_fraction|puweight|TauID_SF_Experimental` in `config_run3_v15_tau_embedding_tauid_es_sf.py`
>
> </details>
>
> **Welche integrierte Luminosität gilt für eure verwendeten 2024C-Daten? Bitte gib den Wert mit Einheit an, zum Beispiel in fb⁻¹ oder pb⁻¹.**
>
> 7.25
>
> Ich verwende **7,25 fb⁻¹** für eure 2024C-Auswahl; dieselbe Einheit steht auch in deinem vorhandenen Closure-Skript. Das entspricht **7250 pb⁻¹**. Die Embedding-Normierung prüfe ich gesondert: Der vorhandene Run-3-Branch enthält dafür einen pauschalen Faktor `0.25`, dessen Bedeutung dort nicht erklärt ist.
>
> <details><summary>Explored 4 files, 4 searches, 6 lists</summary>
>
> - Listed files in `quantities`
> - Listed files in `data`
> - Listed files in `Testfiles`
> - Read `./analysis_configurations/tau/tau_embedding_settings_SFs.py`
> - Read `./analysis_configurations/tau/config_run3_v15_tau_embedding_tauid_es_sf.py`
> - Searched for `emb_genweight|emb_idsel_wgt|emb_triggersel_wgt|iso_wgt_mu_1|id_wgt_mu_1|trg_wgt_single_mu24` in `output.py`
> - Listed files in `tauid_2024C_mt_all_revised_v1`
> - Listed files in `CROWN`
> - Searched for `embedding|Embedding|emb_|MuonIDIso|SingleMuTrigger|PrivateMuon|_SF` in `config_run3_v15_tau_embedding_tauid_es_sf.py`
> - Read `./analysis_configurations/tau/producers/scalefactors.py`
> - Read `./analysis_configurations/tau/config_run3_v15_tau_embedding_tauid_es_sf.py`
> - Searched for `emb_genweight|Embedding|Muon|Selection|GenWeight|weight|2024|Run3|RUN2` in `tau_embedding_settings_SFs.py`
> - Listed files in `CROWNRun`
> - Searched for `EmbGenWeight|emb_genweight|emb_idsel_wgt|emb_triggersel_wgt` in `embedding.py`
>
> </details>
>
> Du sollst nix ändern, mir nur sagen wie und was
>
> Verstanden. Ich habe bisher nichts geändert. Ich zeige dir die nötigen Ergänzungen in `process_selection.py` und erkläre, wofür sie gebraucht werden.
>
> <details><summary>Explored 4 files, a search</summary>
>
> - Searched for `TauEmbeddingMuonIDSF_1_Switch|TauEmbeddingMuonIsoSF_1_Switch|TauEmbeddingSingleMuTriggerSF_Switch|MuonIDIso_SF|SingleMuTriggerSF|output=` in `embedding.py`
> - Read `~/mnt/work/Embedding/SMHTT_UL/smhtt_ul/utils/setup_ul_samples.sh`
> - Read `./analysis_configurations/tau/producers/embedding.py`
> - Read `./analysis_configurations/tau/tau_embedding_settings_SFs.py`
> - Read `./analysis_configurations/tau/tau_embedding_settings_SFs.py`
>
> </details>
</details>

**Ich habe nichts geändert.** Für deinen aktuellen **μτ-BINNING-Aufruf mit 2024C** wären vier Ergänzungen in `process_selection.py` nötig.

1. **Luminosität in `lumi_weight()` ergänzen**

   Nach dem 2018-Zweig bei [Zeile 56](./smhtt_ul/config/shapes/process_selection.py:56), vor `else`:

   ```python
       elif era == "2024":
           lumi = "7.25"  # fb^-1, für unsere ausgewählten 2024C-Daten
   ```

   Die bestehende Rückgabe multipliziert bereits mit `1000`. Daraus werden **7250 pb⁻¹** für die MC-Normierung.

2. **Myon-Triggergewicht für 2024 ergänzen**

   In `MC_base_process_selection()`, innerhalb von `elif channel == "mt"`, nach dem 2018-Triggerzweig bei [Zeile 134](./smhtt_ul/config/shapes/process_selection.py:134):

   ```python
           elif era == "2024":
               trgweight = ("trg_wgt_single_mu24", "trgweight")
   ```

   Das passt zu deiner Auswahl `trg_single_mu24` und `pt_1 > 26`. Eure lokale CROWN-Konfiguration sieht diesen Gewichtszweig für 2024 vor.

3. **Den 2024-Fall in der DY-Normierung ergänzen**

   In `DY_process_selection()`, nach dem 2018-Zweig bei [Zeile 253](./smhtt_ul/config/shapes/process_selection.py:253):

   ```python
       elif era == "2024":
           gen_events_weight = (
               "numberGeneratedEventsWeight",
               "numberGeneratedEventsWeight",
           )
   ```

   Damit ist die Variable auch für 2024 definiert. Dein Binning-Aufruf verwendet bereits `use_stitching=False`; die alten 2018-Stitching-Koeffizienten werden dabei nicht benutzt.

4. **Einen 2024-Embedding-Zweig ergänzen**

   In `ZTT_embedded_process_selection()`, innerhalb von `if "mt" in channel`, beispielsweise zwischen dem 2018- und dem 2016-Zweig:

   ```python
           elif era == "2024" and not apply_wps:
               ztt_embedded_weights.extend(
                   [
                       ("gen_match_1==4 && gen_match_2==5", "emb_veto"),
                       ("iso_wgt_mu_1", "isoweight"),
                       ("id_wgt_mu_1", "idweight"),
                       ("trg_wgt_single_mu24", "trgweight"),
                   ]
               )
   ```

   Die gemeinsamen Embedding-Gewichte stehen bereits weiter oben:

   ```python
   ("emb_genweight", "emb_genweight")
   ("emb_idsel_wgt_1*emb_idsel_wgt_2*emb_triggersel_wgt",
    "emb_selection_weight")
   ```

   Eure lokale CROWN-Konfiguration erzeugt diese Größen mit den vorgesehenen 2024C-Korrekturdateien. Sie müssen deshalb hier nicht nochmals hinzugefügt werden.

   **`and not apply_wps` begrenzt diesen Vorschlag auf die Vorbereitung ohne zusätzliche Tau-ID-Korrektur**, wie sie dein BINNING-Aufruf mit `False` verwendet. Eine spätere Anwendung eigener Tau-ID-SFs müsste separat ergänzt werden.

Diese Ergänzungen schließen die fehlenden 2024-Jahreszweige für deinen aktuellen Aufruf. **Eine erfolgreiche Binning-Produktion prüft anschließend weiterhin nur die ausgewählten Daten.** Ob sämtliche MC- und Embedding-Gewichte in den tatsächlich produzierten Ntuples vorhanden und korrekt normiert sind, muss für die Histogrammproduktion geprüft werden.

> bash-5.1$ git status
> On branch run3_2024
> Your branch is up to date with 'origin/run3_2024'.
>
> Changes not staged for commit:
>   (use "git add <file>..." to update what will be committed)
>   (use "git restore <file>..." to discard changes in working directory)
>         modified:   Dumbledraw (new commits)
>         modified:   datasets (new commits)
>         modified:   ntuple_processor (new commits)
>
> Untracked files:
>   (use "git add <file>..." to include in what will be committed)
>         fake-factor-application/
>
> no changes added to commit (use "git add" and/or "git commit -a")
> bash-5.1$ git switch

Du bist aktuell auf **`run3_2024`**. Hinter `git switch` muss der Zielbranch stehen.

Verfügbare Branches anzeigen:

```bash
git branch -a
```

Falls du zurück zu deinem bisherigen TauID-Branch möchtest:

```bash
git switch tauID_SFs_dev_run3_CW_SK
```

Zu deinem Status: `Dumbledraw`, `datasets` und `ntuple_processor` stehen auf anderen Commits als im Hauptrepository eingetragen. Das bedeutet nicht automatisch, dass du deren Dateien bearbeitet hast. Änderungen an Python- oder Shell-Dateien werden hier nicht angezeigt.

**Die vorgeschlagenen 2024-Ergänzungen müssen zum gewählten Branch passen.** Im zuvor geprüften Stand von `run3_2024` waren bereits 2024-Zweige vorhanden, allerdings mit anderen Normierungseinstellungen.

> Nee ich bin gerade eben erst auf den run3 branch gewechselt und dann steht da das

**Das passt zum Branchwechsel.** Die Submodule sind eigene Git-Repositories und bleiben beim normalen `git switch` auf ihren bisherigen Commits.

Der Branch `run3_2024` erwartet andere Submodule-Commits. Deshalb zeigt Git:

```text
modified: ntuple_processor (new commits)
```

Das bedeutet: **Die ausgecheckte Version stimmt nicht mit der im neuen Branch eingetragenen Version überein.** Es bedeutet nicht, dass du selbst neue Commits erstellt hast. Dasselbe gilt für `Dumbledraw` und `datasets`.

Mit diesem lesenden Befehl kannst du das prüfen:

```bash
git submodule status
```

Ein `+` vor dem Commit kennzeichnet eine solche Abweichung.

`fake-factor-application/` liegt weiterhin im Arbeitsverzeichnis, wird im neuen Branch aber nicht als versionierter Inhalt geführt.

**Für unseren Binning-Schritt ist besonders `ntuple_processor` relevant:** Der Python-Code aus `run3_2024` und die Bibliotheksversion müssen zusammenpassen. Der Branchwechsel allein hat diese Bibliothek noch nicht auf den vorgesehenen Stand gebracht.

> Vergleiche für binning meinen aktuellen Branch tauID_SFs_dev_run3_CW_SK mit run3_2024 und schaue ob du da für deine 3 Punkte Antworten findest wie es da gelöst wurde hinsichtlich channel_selection.py und dem build_binning.py

<details><summary>7 previous messages</summary>

> Ich vergleiche die beiden Branches für den Binning-Ablauf: die Kategorien, die Schnittstelle von `channel_selection.py` und die Vorbereitung von Daten, Embedding und MC. Ich lese nur und ändere nichts.
>
> <details><summary>Explored 4 files, ran 2 commands</summary>
>
> <details><summary>Explored 4 files</summary>
>
> - Read `./gof/build_binning.py`
> - Read `./config/shapes/channel_selection.py`
> - Read `./tau_id_es_measurement/emb_tau_id_sfs_ul.sh`
> - Read `./config/shapes/tauid_measurement_binning.py`
>
> </details>
>
> - Ran `git -c safe.directory=/home/sebastian/mnt/work/Embedding/SMHTT_UL/smhtt_ul branch --show-current; git -c safe.directory=/home/sebastian/mnt/work/Embedding/SMHTT_UL/smhtt_ul for-each-ref --format='%(refname:short) %(objectname:short)' refs/heads refs/remotes/origin`
>
> - Ran `git -c safe.directory=/home/sebastian/mnt/work/Embedding/SMHTT_UL/smhtt_ul --no-pager diff origin/tauID_SFs_dev_run3_CW_SK origin/run3_2024 -- config/shapes/channel_selection.py`
>
> </details>
>
> <details><summary>Ran a command</summary>
>
> - Ran `git -c safe.directory=/home/sebastian/mnt/work/Embedding/SMHTT_UL/smhtt_ul --no-pager diff -- config/shapes/channel_selection.py config/shapes/process_selection.py gof/build_binning.py config/shapes/tauid_measurement_binning.py tau_id_es_measurement/emb_tau_id_sfs_ul.sh`
>
> </details>
>
> <details><summary>Ran a command</summary>
>
> - Ran `git -c safe.directory=/home/sebastian/mnt/work/Embedding/SMHTT_UL/smhtt_ul --no-pager diff HEAD run3_2024 -- config/shapes/channel_selection.py; git -c safe.directory=/home/sebastian/mnt/work/Embedding/SMHTT_UL/smhtt_ul show run3_2024:gof/build_binning.py | sed -n '1,30p;140,186p;270,370p'`
>
> </details>
>
> Der Vergleich zeigt zwei wichtige Unterschiede: `run3_2024` bringt die passende `ntuple_processor`-Version für `WarnDict` mit. Sein `build_binning.py` ist aber ein allgemeines GoF-Binning und erzeugt nicht dieselbe Kategorie-Datei wie dein TauID-Skript. Deine Kategorien `DM0`, `DM1` und `DM1011` sind inzwischen aktiv.
>
> <details><summary>Ran a command</summary>
>
> - Ran `python3 - <<'PY'
> import ast
> import inspect
> import logging
> import subprocess
> from pathlib import Path
> repo = '/home/sebastian/mnt/work/Embedding/SMHTT_UL/smhtt_ul'
> def source(ref, path):
>     return subprocess.check_output(['git', '-c', 'safe.directory=' + repo, 'show', ref + ':' + path], text=True, timeout=30)
> class Selection:
>     def __init__(self, name, cuts=None, weights=None):
>         self.name, self.cuts = name, cuts
> for ref in ['HEAD', 'run3_2024']:
>     module = ast.parse(source(ref, 'config/shapes/channel_selection.py'))
>     namespace = {'Selection': Selection, 'WarnDict': dict, 'logger': logging.getLogger('selection-audit')}
>     definitions = [node for node in module.body if isinstance(node, ast.FunctionDef)]
>     exec(compile(ast.Module(body=definitions, type_ignores=[]), '<selection audit>', 'exec'), namespace)
>     for special in [None, 'TauID', 'TauID_ES']:
>         try:
>             selection = namespace['channel_selection']('mt', '2024', special=special)
>             print(ref, 'special=', special, 'OK; global pt=', selection.cuts.get('pt'), 'mt=', selection.cuts.get('mt'), 'mt_1=', selection.cuts.get('mt_1'))
>         except Exception as exc:
>             print(ref, 'special=', special, type(exc).__name__ + ':', str(exc))
> module = ast.parse(source('run3_2024', 'shapes/produce_shapes.py'))
> fn = next(node for node in module.body if isinstance(node, ast.FunctionDef) and node.name == 'get_analysis_units')
> args = fn.args
> names = [arg.arg for arg in args.args]
> required = len(names) - len(args.defaults)
> print('run3 get_analysis_units required parameters:', names[:required])
> helper = source('run3_2024', 'gof/helper.py')
> helper_module = ast.parse(helper)
> for node in ast.walk(helper_module):
>     if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id == 'get_analysis_units':
>         print('run3 helper call at line', node.lineno, ':', len(node.args), 'positional args; keywords:', [arg.arg for arg in node.keywords])
> PY`
>
> </details>
>
> <details><summary>Ran a command</summary>
>
> - Ran `python3 - <<'PY'
> import ast
> import subprocess
> repo = '/home/sebastian/mnt/work/Embedding/SMHTT_UL/smhtt_ul'
> def source(path):
>     return subprocess.check_output(['git', '-c', 'safe.directory=' + repo, 'show', 'run3_2024:' + path], text=True, timeout=30)
> helper = ast.parse(source('gof/build_binning_helper.py'))
> calls = [node for node in ast.walk(helper) if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id == 'get_analysis_units']
> producer = ast.parse(source('shapes/produce_shapes.py'))
> fn = next(node for node in producer.body if isinstance(node, ast.FunctionDef) and node.name == 'get_analysis_units')
> for arg in fn.args.args:
>     arg.annotation = None
> fn.returns = None
> fn.body = [ast.Pass()]
> fn.decorator_list = []
> namespace = {}
> exec(compile(ast.fix_missing_locations(ast.Module(body=[fn], type_ignores=[])), '<upstream signature audit>', 'exec'), namespace)
> for call in calls:
>     print('Upstream helper line', call.lineno, 'passes', len(call.args), 'positional args and keywords', [arg.arg for arg in call.keywords])
>     try:
>         namespace['get_analysis_units'](*[None] * len(call.args), **{arg.arg: None for arg in call.keywords})
>     except TypeError as exc:
>         print(type(exc).__name__ + ':', exc)
> for path, bounds in [('gof/build_binning_helper.py', (246, 289)), ('config/shapes/channel_selection.py', (280, 297)), ('config/shapes/process_selection.py', (72, 84))]:
>     lines = source(path).splitlines()
>     print(path)
>     for number in range(bounds[0], bounds[1] + 1):
>         print(f'{number}: {lines[number - 1]}')
> PY`
>
> </details>
</details>

**Ja. Der Vergleich liefert eine klare Lösung für `WarnDict`. Das `build_binning.py` aus `run3_2024` ist dagegen ein anderer Binning-Ablauf und kein direkter Ersatz für deinen.**

Verglichen habe ich deinen aktuellen lokalen Stand `4dc475e` mit `run3_2024` bei `77af7d0`. Ich habe nichts geändert.

1. **Kategorien: In deinem aktuellen Branch ist dieser Punkt bereits erledigt.**

   `DM0`, `DM1` und `DM1011` sind jetzt in [tauid_measurement_binning.py:69](./smhtt_ul/config/shapes/tauid_measurement_binning.py:69) aktiv. Damit sind alle neun angeforderten Kategorien definiert.

   `run3_2024` verwendet eine andere Konfiguration:

   - Die kombinierte Kategorie heißt dort `DM10_11`.
   - Die integrierten Kategorien verlangen dort Tau-\(p_T \geq 40\) GeV; bei dir gilt \(p_T \geq 20\) GeV.
   - Die Konfiguration ist statisch und lädt keine tagabhängige TauID-Binning-Datei.

   Eine Übernahme würde deshalb deine Kategorien und deren Ereignisauswahl verändern.

2. **`channel_selection.py`: `WarnDict` wird durch die passende Bibliotheksversion unterstützt.**

   Beide Branches verwenden weiterhin:

   ```python
   cuts = WarnDict()
   ...
   return Selection(name="mt", cuts=cuts)
   ```

   Der entscheidende Unterschied ist der eingetragene Submodul-Commit:

   | Branch | `ntuple_processor` |
   |---|---|
   | Dein TauID-Branch | `387b455` |
   | `run3_2024` | `3137642` |

   In der neueren Version existiert `WarnDict`, und `Selection` wandelt es automatisch in die benötigte Liste um. **Das ist die konkrete Lösung aus `run3_2024`: Code und Bibliotheksversion passen zusammen.** Eine manuelle Umwandlung aller Schnitte ist dafür nicht erforderlich. [Implementierung der neueren Bibliothek](https://github.com/KIT-CMS/ntuple_processor/blob/313764285f9b2b734ef713cdbc07f2e47fe94d6f/utils/_booking.py#L213)

   Jetzt konnte ich auch die Warnfunktion eindeutig prüfen: Beim Überschreiben eines vorhandenen Schlüssels wird gewarnt und anschließend der Wert ersetzt.

   **Die physikalische Auswahl solltest du trotzdem nicht vollständig übernehmen:** In `run3_2024` funktioniert 2024 im allgemeinen Zweig `special=None`. Dein benötigtes `special="TauID_ES"` wird dort nicht unterstützt. Außerdem gelten dort zusätzliche Schnitte wie `pt_2 > 25`, `mt_1 < 60` und ein Jet-Vetomap-Schnitt. Dein aktueller TauID-Zweig besitzt bereits seine eigene 2024-Auswahl.

3. **`build_binning.py`: Auch `run3_2024` bereitet weiterhin MC vor.**

   Dein Ablauf ist:

   ```text
   Alle Samples laden
   → Daten, Embedding und MC vorbereiten
   → Daten auswählen
   → eigenes Binning je TauID-Kategorie berechnen
   ```

   Der Run-3-Branch verwendet ein allgemeines **GoF-Binning**:

   ```text
   Alle konfigurierten Samples laden
   → Daten und MC vorbereiten
   → Daten auswählen
   → allgemeines Variablen-Binning berechnen
   ```

   Dort ist Embedding im allgemeinen Produzenten auskommentiert und in der 2024-Sampleliste nicht enthalten. **Der Branch demonstriert deshalb keine Lösung für deine 2024-Embedding-Vorbereitung.**

   Auch die Ausgabe unterscheidet sich:

   | Dein TauID-Binning | Run-3-GoF-Binning |
   |---|---|
   | Eigenes Binning je DM-Kategorie | Allgemeines Binning je Variable |
   | `binning_2024_mt_<TAG>.yaml` | `binning_2024_mt.yaml` |
   | Kategorieeinträge in der YAML | Variableneinträge in der YAML |

   Zusätzlich fehlt im Run-3-Helferaufruf die Übergabe von drei Pflichtargumenten: `apply_tauid`, `vs_jet_wp` und `vs_ele_wp`. Den daraus entstehenden `TypeError` habe ich isoliert nachgestellt. Dieser Aufruf wird bei vorhandenem Skim-Cache umgangen. [Betroffener Helferaufruf](https://github.com/KIT-CMS/smhtt_ul/blob/77af7d0dcba0e14f122e0d6e398a4f5253c4a6ed/gof/build_binning_helper.py#L281)

**Für dein gewünschtes Vorgehen sind damit zwei Arbeiten offen:** die passende `ntuple_processor`-Version verwenden und die gezielten 2024-Zweige in `process_selection.py` ergänzen. Die Run-3-Normierung muss dabei an eure Produktion angepasst werden: Dort stehen `218.9` als Luminosität und ein pauschaler Embedding-Faktor `0.25`; eure bestätigte 2024C-Luminosität beträgt **7,25 fb⁻¹**.

> dann sag mir was zu tun ist

Für deinen **TauID-Binning-Aufruf** brauchst du die passende Bibliotheksversion und vier Ergänzungen in [process_selection.py](./smhtt_ul/config/shapes/process_selection.py).

1. **`ntuple_processor` auf die passende Version setzen**

   Aus dem Verzeichnis `smhtt_ul`, auf deinem Branch `tauID_SFs_dev_run3_CW_SK`:

   ```bash
   git -C ntuple_processor fetch origin
   git -C ntuple_processor switch --detach 313764285f9b2b734ef713cdbc07f2e47fe94d6f
   ```

   Danach wird `ntuple_processor` im Hauptrepository als geändert angezeigt. Das ist die erwartete Folge des Versionswechsels.

   Die `WarnDict`-Verwendung in `channel_selection.py` kann damit bestehen bleiben.

2. **2024C-Luminosität ergänzen**

   In `lumi_weight()`, nach dem 2018-Zweig und vor `else`:

   ```python
       elif era == "2024":
           lumi = "7.25"  # fb^-1 für unsere 2024C-Auswahl
   ```

   Die bestehende Rückgabe rechnet bereits auf **7250 pb⁻¹** um.

3. **2024-Myon-Triggergewicht ergänzen**

   In `MC_base_process_selection()`, innerhalb von `elif channel == "mt"`, nach dem 2018-Triggerzweig:

   ```python
           elif era == "2024":
               trgweight = ("trg_wgt_single_mu24", "trgweight")
   ```

   Das passt zu deiner Auswahl mit `trg_single_mu24` und `pt_1 > 26`.

4. **2024 in der DY-Normierung ergänzen**

   In `DY_process_selection()`, nach dem 2018-Zweig:

   ```python
       elif era == "2024":
           gen_events_weight = (
               "numberGeneratedEventsWeight",
               "numberGeneratedEventsWeight",
           )
   ```

   Dadurch ist die Variable auch für 2024 definiert. Dein Binning-Aufruf verwendet bereits `use_stitching=False`.

5. **2024-Embedding vorbereiten**

   In `ZTT_embedded_process_selection()`, innerhalb von `if "mt" in channel`, zwischen den bestehenden Jahreszweigen:

   ```python
           elif era == "2024" and not apply_wps:
               ztt_embedded_weights.extend(
                   [
                       ("gen_match_1==4 && gen_match_2==5", "emb_veto"),
                       ("iso_wgt_mu_1", "isoweight"),
                       ("id_wgt_mu_1", "idweight"),
                       ("trg_wgt_single_mu24", "trgweight"),
                   ]
               )
   ```

   Die gemeinsamen Gewichte `emb_genweight` und die Embedding-Selektionsgewichte werden weiter oben bereits hinzugefügt.

   **`not apply_wps` passt zum aktuellen BINNING-Aufruf**, der hier `False` übergibt. Eine spätere Anwendung eigener Tau-ID-SFs wäre gesondert zu ergänzen.

6. **Bibliothek prüfen und BINNING starten**

   ```bash
   source utils/setup_root.sh

   python3 - <<'PY'
   from ntuple_processor.utils import Selection, WarnDict
   cuts = WarnDict()
   cuts["test"] = "1"
   Selection(name="test", cuts=cuts)
   print("Schnittstelle passt.")
   PY
   ```

   Wenn der Test erfolgreich ist:

   ```bash
   sh make_sfs_18.sh BINNING
   ```

Die Kategorien sind bereits aktiviert. Erwartetes Ergebnis ist:

```text
config/gof_binning/binning_2024_mt_First_try_Run3_2024C.yaml
```

Diese Schritte beheben die gefundenen Schnittstellen- und Jahreszweigprobleme. Die tatsächlichen Gewichtszweige und die MC-/Embedding-Normierung müssen für die spätere Histogrammproduktion noch an den produzierten Ntuples geprüft werden.

> warum den commit : git -C ntuple_processor fetch origin
> git -C ntuple_processor switch --detach 313764285f9b2b734ef713cdbc07f2e47fe94d6f

**Weil genau dieser Commit im von mir verglichenen `run3_2024`-Stand (`77af7d0`) als Version von `ntuple_processor` eingetragen ist.**

In dieser Bibliotheksversion:

- existiert `WarnDict`;
- wird es beim Import bereitgestellt;
- wandelt `Selection` die gespeicherten Schnitte automatisch in die benötigte Liste um.

Damit passt die Bibliothek zur Verwendung in deiner `channel_selection.py`.

Du kannst den eingetragenen Commit selbst prüfen:

```bash
git ls-tree run3_2024 ntuple_processor
```

Im verglichenen Stand lautet die Ausgabe:

```text
160000 commit 313764285f9b2b734ef713cdbc07f2e47fe94d6f ntuple_processor
```

Die beiden Befehle bedeuten:

```bash
git -C ntuple_processor fetch origin
```

Lädt verfügbare Commits und aktualisiert die Remote-Verweise im Unterrepository.

```bash
git -C ntuple_processor switch --detach 313764285f9b2b734ef713cdbc07f2e47fe94d6f
```

Checkt genau diese Bibliotheksversion aus. `--detach` bedeutet, dass du direkt auf einem Commit stehst.

**Falls dein `git ls-tree` einen anderen Commit zeigt, sollten wir diesen aktuellen Branchstand prüfen, bevor du die Version wechselst.**

> bin aber schon im ntuple processor Ordner

Dann lässt du `-C ntuple_processor` weg:

```bash
git fetch origin
git switch --detach 313764285f9b2b734ef713cdbc07f2e47fe94d6f
```

Anschließend zurück nach `smhtt_ul`:

```bash
cd ..
```

`-C ntuple_processor` war nur die Pfadangabe für den Aufruf aus dem übergeordneten Verzeichnis.

> warum nicht wie in 2018 anpassen :         elif era == "2018":
>             trgweight = (
>                         "((pt_1>=25 && pt_1<28) * trg_wgt_single_mu24) + ((pt_1>28)* trg_wgt_single_mu27)",
>                         "trgweight",
>                     )
>         elif era == "2024":
>             trgweight = ("trg_wgt_single_mu24", "trgweight")

**Die Gewichtung muss zu den Triggern passen, die deine Ereignisauswahl verwendet.**

Die 2018-Formel kombiniert zwei Triggergewichte:

- \(25 \leq p_T^\mu < 28\) GeV → `trg_wgt_single_mu24`
- \(p_T^\mu > 28\) GeV → `trg_wgt_single_mu27`

**Deine aktuelle 2024-Auswahl verwendet ausschließlich `trg_single_mu24` und verlangt `pt_1 > 26`.** Daher bekommen auch Myonen mit beispielsweise 35 GeV das Muon24-Gewicht:

```python
elif era == "2024":
    trgweight = ("trg_wgt_single_mu24", "trgweight")
```

Du könntest den Offline-Schnitt zusätzlich in die Formel schreiben, wie im verglichenen Run-3-Branch:

```python
elif era == "2024":
    trgweight = (
        "(pt_1 > 26) * trg_wgt_single_mu24",
        "trgweight",
    )
```

**Für die ausgewählten Ereignisse sind beide Varianten gleich**, weil `channel_selection.py` bereits `pt_1 > 26` fordert. Eine Kombination mit Muon27 wäre erst bei einer entsprechend angepassten Triggerauswahl sinnvoll.

> aber dann steht doch ein * drin, was macht der

**`*` bedeutet Multiplikation.**

Bei diesem Ausdruck:

```python
(pt_1 > 26) * trg_wgt_single_mu24
```

liefert der Vergleich `pt_1 > 26` entweder **1** für „wahr“ oder **0** für „falsch“.

Angenommen, das Triggergewicht beträgt `0.98`:

| Myon-\(p_T\) | Vergleich | Ergebnis |
|---|---|---|
| 30 GeV | wahr → 1 | `1 * 0.98 = 0.98` |
| 24 GeV | falsch → 0 | `0 * 0.98 = 0` |

So wirkt die Bedingung wie ein **Schalter für das Gewicht**.

In deiner aktuellen Auswahl haben bereits alle berücksichtigten Myonen `pt_1 > 26`. Deshalb wird immer mit **1** multipliziert, und `trg_wgt_single_mu24` allein liefert dasselbe Ergebnis.

> warum für 2024 nicht so : elif era == "2018":
>             ztt_embedded_weights.extend(
>                 [
>                     ("gen_match_1==4 && gen_match_2==5", "emb_veto"),
>                     ("iso_wgt_mu_1", "isoweight"),
>                     ("id_wgt_mu_1", "idweight"),
>                     (
>                         "((pt_1>=25 && pt_1<28) * trg_wgt_single_mu24) + ((pt_1>28)* trg_wgt_single_mu27)",
>                         "trgweight",
>                     ),
>                 ]
>             )
>             if apply_wps:
>                 ztt_embedded_weights.extend(
>                 [
>                     (f"((gen_match_2==5)*id_wgt_tau_vsJet_{vs_jet_wp}_2 + (gen_match_2!=5))", "taubyIsoIdWeight")
>                 ]
>                 )
>             if not apply_wps:
>                 pass

**Die Struktur mit `extend()` und `if apply_wps` kannst du auch für 2024 verwenden.** Meine vorherige Variante war auf deinen aktuellen BINNING-Aufruf mit `apply_wps=False` beschränkt.

Für eine entsprechende 2024-Version wären zwei Dinge wichtig:

1. **Das Triggergewicht anpassen**

   Die Kombination aus Muon24 und Muon27 wird durch den für eure 2024-Auswahl verwendeten Muon24-Trigger ersetzt:

   ```python
   ("trg_wgt_single_mu24", "trgweight"),
   ```

2. **Den optionalen Tau-ID-SF richtig einordnen**

   Dieser Teil:

   ```python
   if apply_wps:
       ztt_embedded_weights.extend(
           [
               (
                   f"((gen_match_2==5)*id_wgt_tau_vsJet_{vs_jet_wp}_2"
                   " + (gen_match_2!=5))",
                   "taubyIsoIdWeight",
               )
           ]
       )
   ```

   wendet einen **bereits vorhandenen Tau-ID-Korrekturfaktor** an. Dafür muss der entsprechende Gewichtszweig in euren 2024-Ntuples oder Friends vorhanden und gültig sein.

   **`apply_wps=False` bedeutet hier nicht, dass der Working Point ignoriert wird.** Den WP-Schnitt setzt `channel_selection.py` weiterhin. Es wird lediglich dieser zusätzliche Tau-ID-SF nicht angewendet.

Für deinen BINNING-Aufruf ist `apply_wps=False`; der optionale Block würde daher übersprungen. Die Zeilen

```python
if not apply_wps:
    pass
```

führen keine Aktion aus und können entfallen.

> dann gib mir den Block dafür

Diesen Block in `ZTT_embedded_process_selection()` innerhalb von `if "mt" in channel` neben die anderen Jahreszweige setzen:

```python
        elif era == "2024":
            ztt_embedded_weights.extend(
                [
                    ("gen_match_1==4 && gen_match_2==5", "emb_veto"),
                    ("iso_wgt_mu_1", "isoweight"),
                    ("id_wgt_mu_1", "idweight"),
                    ("trg_wgt_single_mu24", "trgweight"),
                ]
            )

            if apply_wps:
                ztt_embedded_weights.extend(
                    [
                        (
                            f"((gen_match_2==5)*id_wgt_tau_vsJet_{vs_jet_wp}_2"
                            " + (gen_match_2!=5))",
                            "taubyIsoIdWeight",
                        )
                    ]
                )
```

Für BINNING ist `apply_wps=False`. Bei `True` muss der passende Tau-ID-Gewichtszweig vorhanden und gültig sein.

> prüfe ob ich alles habe

<details><summary>5 previous messages</summary>

> Ich prüfe den aktuellen Stand: die vier 2024-Ergänzungen, die Bibliotheksversion, die Kategorien und den BINNING-Aufruf. Ich ändere nichts.
>
> <details><summary>Explored 3 files, ran a command</summary>
>
> - Ran `python3 - <<'PY'
> import ast
> import importlib.util
> from pathlib import Path
> paths = ['config/shapes/process_selection.py', 'config/shapes/channel_selection.py', 'config/shapes/tauid_measurement_binning.py', 'config/shapes/file_names_2024C_revised.py', 'gof/build_binning.py', 'shapes/produce_shapes_tauid_es.py']
> for path in paths:
>     ast.parse(Path(path).read_text(), filename=path)
>     print('Syntax OK:', path)
> for name in ['ROOT', 'XRootD', 'uproot']:
>     print('Module available:', name, importlib.util.find_spec(name) is not None)
> PY`
>
> <details><summary>Explored 5 files</summary>
>
> - Read `./gof/build_binning.py`
> - Read `./gof/build_binning.py`
> - Read `./config/shapes/channel_selection.py`
> - Read `./config/shapes/channel_selection.py`
> - Read `./utils/setup_root.sh`
>
> </details>
>
> </details>
>
> Die 2024-Ergänzungen sind vorhanden, aber der Embedding-Block steht an der falschen Stelle: `elif era == "2024"` kommt nach dem abschließenden `else`. Das verursacht einen Python-Syntaxfehler in Zeile 586. Ich prüfe noch die übrigen Einstellungen und die Bibliotheksversion.
>
> <details><summary>Explored 2 files, a search, ran a command</summary>
>
> <details><summary>Explored 2 files, a search</summary>
>
> - Read `./config/shapes/process_selection.py`
> - Read `./ntuple_processor/utils/__init__.py`
> - Searched for `^class WarnDict|def setup_and_info|def set_cuts` in `_booking.py`
>
> </details>
>
> - Ran `bash -n make_sfs_18.sh tau_id_es_measurement/emb_tau_id_sfs_ul.sh utils/setup_ul_samples.sh utils/setup_root.sh; python3 - <<'PY'
> import ast
> import importlib.util
> from pathlib import Path
> paths = ['config/shapes/channel_selection.py', 'config/shapes/tauid_measurement_binning.py', 'config/shapes/file_names_2024C_revised.py', 'gof/build_binning.py', 'shapes/produce_shapes_tauid_es.py']
> for path in paths:
>     ast.parse(Path(path).read_text(), filename=path)
>     print('Syntax OK:', path)
> for name in ['ROOT', 'XRootD', 'uproot']:
>     print('Module available:', name, importlib.util.find_spec(name) is not None)
> PY`
>
> </details>
>
> <details><summary>Ran a command</summary>
>
> - Ran `git -c safe.directory=/home/sebastian/mnt/work/Embedding/SMHTT_UL/smhtt_ul branch --show-current; git -c safe.directory=/home/sebastian/mnt/work/Embedding/SMHTT_UL/smhtt_ul --no-pager diff --stat; git -c safe.directory=/home/sebastian/mnt/work/Embedding/SMHTT_UL/smhtt_ul --no-pager diff -- config/shapes/process_selection.py`
>
> </details>
</details>

**Fast: Die benötigten Ergänzungen sind da, aber ein Syntaxfehler verhindert den Start.**

In [process_selection.py:586](./smhtt_ul/config/shapes/process_selection.py:586) steht `elif era == "2024"` **nach dem abschließenden `else`**. Ein `elif` muss davor stehen.

Verschiebe diesen Block aus den aktuellen Zeilen 582–585:

```python
        else:
            raise ValueError(
                f"Embedded process selection for given era {era} not yet implemented"
            )
```

**Hinter deinen vollständigen 2024-Block**, unmittelbar vor:

```python
    elif "et" in channel:
```

Damit stimmt die Reihenfolge: Jahreszweige → abschließendes `else`.

Bereits korrekt vorhanden sind:

- `ntuple_processor` auf `3137642`, inklusive funktionierender `WarnDict`-Umwandlung.
- Luminosität **7,25 fb⁻¹**.
- Muon24-Gewicht für 2024-MC.
- DY-Normierung für 2024.
- Inhalt des neuen 2024-Embedding-Blocks.
- 2024-μτ-Selektion, alle neun Kategorien, Sampleimport und BINNING-Pfade.

Ich habe die Umordnung **nur im Arbeitsspeicher** geprüft. Danach funktionieren die isolierten Prozessfunktionen für 2018 und 2024 ohne weitere Jahresfehler im verwendeten Aufrufpfad.

Nach deiner Korrektur kannst du die Syntax prüfen:

```bash
python3 -m py_compile config/shapes/process_selection.py
```

Wenn das ohne Fehler durchläuft, starte aus `smhtt_ul`:

```bash
sh make_sfs_18.sh BINNING
```

Ich habe nichts geändert. Einen vollständigen Lauf mit euren ROOT-Dateien konnte ich hier nicht prüfen.

> Prüde , und sag mir wo wir apply_wps ausgeschaltet haben

<details><summary>2 previous messages</summary>

> Ich prüfe die korrigierte Datei und verfolge, wo der BINNING-Aufruf `apply_wps=False` setzt.
>
> <details><summary>Explored 3 files, ran a command</summary>
>
> <details><summary>Explored 3 files</summary>
>
> - Read `./gof/build_binning.py`
> - Read `./shapes/produce_shapes_tauid_es.py`
> - Read `./config/shapes/channel_selection.py`
>
> </details>
>
> - Ran `python3 - <<'PY'
> import ast
> from pathlib import Path
> path = Path('config/shapes/process_selection.py')
> module = ast.parse(path.read_text(), filename=str(path))
> print('process_selection.py: Python-Syntax gültig')
> fn = next(node for node in module.body if isinstance(node, ast.FunctionDef) and node.name == 'ZTT_embedded_process_selection')
> print('Embedding-Funktion ab Zeile', fn.lineno)
> for node in ast.walk(fn):
>     if isinstance(node, ast.If) and isinstance(node.test, ast.Compare) and isinstance(node.test.left, ast.Name) and node.test.left.id == 'era' and any(isinstance(value, ast.Constant) and value.value == '2024' for value in node.test.comparators):
>         print('2024-Embedding-Zweig ab Zeile', node.lineno)
> PY
> nl -ba config/shapes/process_selection.py | sed -n '572,617p'`
>
> </details>
</details>

**Der Syntaxfehler ist behoben.** Der 2024-Embedding-Zweig steht jetzt korrekt vor dem abschließenden `else`, und die Datei besteht die Python-Syntaxprüfung.

**Ausgeschaltet wird der Schalter im BINNING-Aufruf bei [build_binning.py:462](./smhtt_ul/gof/build_binning.py:462):**

```python
"TauID_ES",
False,
```

Dieses `False` wird an den Parameter **`apply_tauid`** von `get_analysis_units()` übergeben.

In [produce_shapes_tauid_es.py:295](./smhtt_ul/shapes/produce_shapes_tauid_es.py:295) wird es anschließend weitergereicht:

```python
apply_wps=apply_tauid,
```

Der Weg ist also:

```text
BINNING: False
    → apply_tauid=False
    → apply_wps=False
```

Dadurch wird der Block `if apply_wps:` in [process_selection.py:592](./smhtt_ul/config/shapes/process_selection.py:592) übersprungen.

**Das schaltet hier den zusätzlichen Tau-ID-Korrekturfaktor für Embedding aus.** Die Working-Point-Schnitte in `channel_selection.py` werden weiterhin angewendet.

> aber was macht dieses apply_wps im Code und warum brauchen wir es physikalisch

> aber was macht dieses apply_wps im Code und warum brauchen wir es physikalisch

**`apply_wps` steuert hier, ob ein vorhandener Tau-ID-Scale-Factor auf Embedding-Ereignisse angewendet wird.** Der Name ist etwas irreführend: Die Auswahl des Working Points erfolgt unabhängig davon.

Es gibt zwei getrennte Schritte:

1. **Tau auswählen:** Besteht der Tau beispielsweise den Working Point `Tight`? Das prüft `channel_selection.py` mit:
   ```python
   id_tau_vsJet_Tight_2 > 0.5
   ```

2. **Effizienz korrigieren:** Wird dieser Working Point in Embedding genauso häufig bestanden wie in echten Daten? Dafür dient der zusätzliche Scale Factor.

Ein vereinfachtes Beispiel: Von echten hadronischen Taus bestehen in Daten **80 %** den WP, in Embedding **85 %**. Die Effizienzkorrektur wäre:

\[
SF=\frac{\varepsilon_\text{Daten}}{\varepsilon_\text{Embedding}}
=\frac{0{,}80}{0{,}85}\approx0{,}94.
\]

Ein ausgewähltes Embedding-Ereignis bekommt dann das zusätzliche Gewicht **0,94**. Damit wird die vorhergesagte Anzahl bestandener Taus an die Daten angepasst.

Im [Embedding-Code](./smhtt_ul/config/shapes/process_selection.py:592) bedeutet das:

- **`apply_wps=True`:** Der Tau-ID-Gewichtsausdruck wird zur Gewichtsliste hinzugefügt und später beim Histogrammfüllen multipliziert.
- **`apply_wps=False`:** Dieser zusätzliche Faktor wird weggelassen.

Die Formel wendet ihn nur auf echte hadronische Taus mit `gen_match_2 == 5` an. Andere Kandidaten erhalten an dieser Stelle den Faktor **1**.

**Für die Messung eines neuen Embedding-Tau-ID-SFs wollen wir zunächst die unkorrigierte Abweichung bestimmen.** Einen bereits bestimmten SF kann man anschließend in einer Analyse anwenden.

Für dein aktuelles **Binning** werden ausschließlich Daten verwendet. Deshalb beeinflusst dieser Embedding-Schalter die berechneten Bin-Grenzen ohnehin nicht.

> okay top, dann prüfe was ich gemacht habe und gib mir den Vefehl

<details><summary>3 previous messages</summary>

> Ich prüfe deine aktuellen Änderungen und den BINNING-Aufruf. Danach gebe ich dir den Startbefehl. Ich ändere nichts.
>
> <details><summary>Ran 3 commands</summary>
>
> - Ran `sed -n '1,25p' make_sfs_18.sh; sed -n '106,120p' tau_id_es_measurement/emb_tau_id_sfs_ul.sh; sed -n '450,470p' gof/build_binning.py; sed -n '1,22p' ntuple_processor/utils/__init__.py; bash -n make_sfs_18.sh tau_id_es_measurement/emb_tau_id_sfs_ul.sh utils/setup_ul_samples.sh utils/setup_root.sh`
> - Ran `python3 - <<'PY'
> import ast
> from pathlib import Path
> paths = ['config/shapes/process_selection.py', 'config/shapes/channel_selection.py', 'config/shapes/tauid_measurement_binning.py', 'config/shapes/file_names_2024C_revised.py', 'gof/build_binning.py', 'shapes/produce_shapes_tauid_es.py']
> for path in paths:
>     ast.parse(Path(path).read_text(), filename=path)
>     print('Syntax OK:', path)
> source = Path('config/shapes/process_selection.py').read_text()
> module = ast.parse(source)
> for name in ['lumi_weight', 'MC_base_process_selection', 'DY_process_selection', 'ZTT_embedded_process_selection']:
>     fn = next(node for node in module.body if isinstance(node, ast.FunctionDef) and node.name == name)
>     for node in ast.walk(fn):
>         if isinstance(node, ast.If) and isinstance(node.test, ast.Compare) and isinstance(node.test.left, ast.Name) and node.test.left.id == 'era' and any(isinstance(value, ast.Constant) and value.value == '2024' for value in node.test.comparators):
>             print(name, '2024 block:', ast.get_source_segment(source, node).split('\n        else:')[0][:1900])
> PY`
> - Ran `git -c safe.directory=/home/sebastian/mnt/work/Embedding/SMHTT_UL/smhtt_ul/ntuple_processor -C ntuple_processor rev-parse --short HEAD; sed -n '1,17p' utils/setup_ul_samples.sh`
>
> </details>
>
> <details><summary>Ran a command</summary>
>
> - Ran `python3 - <<'PY'
> import ast
> from pathlib import Path
> path = Path('gof/build_binning.py')
> source = path.read_text()
> lines = source.splitlines(keepends=True)
> assert lines[461].startswith('<'), repr(lines[461])
> lines[461] = lines[461][1:]
> ast.parse(''.join(lines), filename=str(path))
> print('build_binning.py: Nach Entfernen des einzelnen < in Zeile 462 ist die Syntax gültig (nur im Speicher geprüft).')
> for path in ['shapes/produce_shapes_tauid_es.py', 'config/shapes/process_selection.py']:
>     module = ast.parse(Path(path).read_text(), filename=path)
>     print('Syntax OK:', path)
>     if path.endswith('process_selection.py'):
>         namespace = {}
>         class Selection:
>             def __init__(self, name, cuts=None, weights=None):
>                 self.weights = weights or []
>         namespace['Selection'] = Selection
>         definitions = [node for node in module.body if isinstance(node, ast.FunctionDef)]
>         exec(compile(ast.Module(body=definitions, type_ignores=[]), '<process audit>', 'exec'), namespace)
>         print('2024 lumi:', namespace['lumi_weight']('2024'))
>         for name in ['MC_base_process_selection', 'DY_process_selection', 'TT_process_selection', 'ST_process_selection', 'VV_process_selection', 'W_process_selection', 'ZTT_embedded_process_selection']:
>             result = namespace[name](channel='mt', era='2024', apply_wps=False, use_stitching=False)
>             print('2024 mt preparation OK:', name)
> PY`
>
> </details>
</details>

**Ein Tippfehler verhindert noch den Start:** In [build_binning.py:462](./smhtt_ul/gof/build_binning.py:462) steht ein versehentliches `<` vor `False`. Entferne dieses Zeichen. Die Zeile muss so aussehen:

```python
            False,
```

Die übrigen geprüften Einstellungen passen: Bibliotheksversion, 2024-Ergänzungen, Kategorien, Sampleimport und Pfade.

Danach auf deinem Server starten:

```bash
cd /work/skaiser/Embedding/SMHTT_UL/smhtt_ul
sh make_sfs_18.sh BINNING
```

Erwartete Ausgabe:

```text
config/gof_binning/binning_2024_mt_First_try_Run3_2024C.yaml
```

Ich habe nichts geändert. Ein vollständiger Lauf mit euren Remote-Ntuples wurde hier nicht getestet.

> User context
>
> Attachments:
> - bash-5.1$ sh make_sfs_18.sh BINNING tauid_2024C_mt_all_revised_v1 Tight TES pre…: `~/.codex/attachments/84f9dbca-e3a0-4fd7-8323-0a1c92806065/Pasted text.txt`

<details><summary>2 previous messages</summary>

> Ich lese die Terminalausgabe und prüfe, wie weit der BINNING-Lauf gekommen ist und ob ein Fehler aufgetreten ist.
>
> <details><summary>Explored 5 files</summary>
>
> - Read `~/.codex/attachments/84f9dbca-e3a0-4fd7-8323-0a1c92806065/Pasted text.txt`
> - Read `~/.codex/attachments/84f9dbca-e3a0-4fd7-8323-0a1c92806065/Pasted text.txt`
> - Read `./config/shapes/tauid_measurement_binning.py`
> - Read `./gof/build_binning.py`
> - Read `./tau_id_es_measurement/emb_tau_id_sfs_ul.sh`
>
> </details>
</details>

**In diesem Ausschnitt ist noch kein Abbruch zu sehen.** ROOT wurde geladen, und Python baut gerade die Kategorien auf.

Die Meldung

```text
Could not load special binning … Using default binning.
```

ist **beim ersten Lauf erwartbar**: Die passende YAML-Datei soll durch diesen Lauf erst entstehen. Der Code fängt den Ladefehler ab und verwendet zunächst Standard-Bins zum Aufbau der Kategorien. Anschließend werden die neuen Grenzen aus den ausgewählten Daten berechnet.

Auch `True:False` bedeutet hier nur: **Es wurde noch kein vorhandenes spezielles Binning geladen.**

Trotz der Kopfzeile `mm,mt` verarbeitet dieser BINNING-Block nur **`mt`**.

Deine Ausgabe endet mitten beim Laden der Kategorien. Ob die anschließende Dateisuche und Berechnung funktionieren, zeigt dieser Ausschnitt noch nicht. Am Ende sollte entstehen:

```text
config/gof_binning/binning_2024_mt_First_try_Run3_2024C.yaml
```

**Wegen der gezeigten Meldung musst du nichts ändern.** Falls danach ein Fehler kommt, sind die letzten Zeilen einschließlich des Tracebacks entscheidend.

> User context
>
> Attachments:
> - [2026-10-16 14:23:06] INFO __main__ Building chain DM0 build_binnin[0/7003] [20…: `~/.codex/attachments/965be3d9-3d3b-449f-b645-914f224bf777/Pasted text.txt`

<details><summary>3 previous messages</summary>

> Ich lese die neue Ausgabe und prüfe, was beim Aufbau der Ereigniskette für `DM0` passiert.
>
> <details><summary>Explored a file</summary>
>
> - Read `~/.codex/attachments/965be3d9-3d3b-449f-b645-914f224bf777/Pasted text.txt`
>
> </details>
>
> <details><summary>Explored a file, ran a command</summary>
>
> <details><summary>Explored a file</summary>
>
> - Read `./tau_id_es_measurement/emb_tau_id_sfs_ul.sh`
>
> </details>
>
> - Ran `python3 - <<'PY'
> from pathlib import Path
> import math
> import yaml
> path = Path('config/gof_binning/binning_2024_mt_First_try_Run3_2024C.yaml')
> if not path.exists():
>     print('Ergebnisdatei im lokalen Arbeitsverzeichnis nicht vorhanden:', path)
> else:
>     result = yaml.safe_load(path.read_text())
>     print('Datei:', path)
>     print('Kategorien:', list(result))
>     expected = {'DM0','DM1','DM1011','DM0_PT20_40','DM1_PT20_40','DM1011_PT20_40','DM0_PT40_200','DM1_PT40_200','DM1011_PT40_200'}
>     print('Fehlende Kategorien:', sorted(expected - set(result)))
>     for category, variables in result.items():
>         edges = variables['m_vis']['bins']
>         valid = len(edges) >= 2 and all(math.isfinite(edge) for edge in edges) and all(a < b for a, b in zip(edges, edges[1:]))
>         print(category, 'Bins:', len(edges)-1, 'Grenzen gültig:', valid, 'Bereich:', (edges[0], edges[-1]))
> PY`
>
> </details>
</details>

**Das Binning wurde erfolgreich erzeugt.** Ich habe die [Ergebnisdatei](./smhtt_ul/config/gof_binning/binning_2024_mt_First_try_Run3_2024C.yaml) geprüft:

- Alle **neun angeforderten Kategorien** sind enthalten.
- Jede Kategorie hat **zehn `m_vis`-Bins**.
- Die Bin-Grenzen sind gültige Zahlen und streng aufsteigend.

Die Meldungen zur Validierungsinformation für Daten, EMB und MC gehören zur Vorbereitung der Datasets.

Der `FutureWarning` von ROOT ist ein Hinweis auf eine Schnittstellenänderung und hat diesen Lauf nicht verhindert.

**„Producing shapes“ wird anschließend vom Shellskript immer ausgegeben.** Die Histogrammproduktion wurde durch deinen `BINNING`-Aufruf noch nicht gestartet; sie gehört zum separaten Modus `CONTROL`.

> die binning files von Jan aus 2018 für mt sehen aber bisschen anders aus oder ?

<details><summary>2 previous messages</summary>

> Ich vergleiche Jans `binning_2018_mt.yaml` mit deiner erzeugten 2024-Datei und prüfe, wofür die beiden Formate verwendet werden.
>
> <details><summary>Explored 3 files, 2 searches, a list, ran a command</summary>
>
> <details><summary>Explored 3 files, 2 searches, a list</summary>
>
> - Read `./config/gof_binning/binning_2018_mt.yaml`
> - Read `./config/gof_binning/binning_2024_mt_First_try_Run3_2024C.yaml`
> - Searched for `def load_gof_binning|binning_.*yaml|special_binning|load_tauid_categorization` in `gof_binning.py`
> - Listed files in `gof_binning`
> - Searched for `^m_vis:|^pt_1:|^pt_2:|^mt_1:` in `binning_2018_mt.yaml`
> - Read `./gof/build_binning.py`
>
> </details>
>
> - Ran `python3 - <<'PY'
> from pathlib import Path
> import yaml
> for filename in ['binning_2018_mt.yaml','binning_2024_mt_First_try_Run3_2024C.yaml']:
>     data = yaml.safe_load((Path('config/gof_binning') / filename).read_text())
>     print(filename, 'top-level entries:', len(data))
>     if 'm_vis' in data:
>         print('m_vis:', data['m_vis'])
>     else:
>         print('Variables per category:', {name: list(values) for name, values in data.items()})
> PY
> nl -ba config/shapes/gof_binning.py | sed -n '1,100p'; nl -ba config/shapes/tauid_measurement_binning.py | sed -n '163,185p'; nl -ba shapes/produce_shapes_tauid_es.py | sed -n '398,425p'`
>
> </details>
</details>

**Ja. Die Dateien unterscheiden sich vor allem in ihrer Aufteilung:**

| | Jans 2018-Datei | Deine 2024-Datei |
|---|---|---|
| Oberste Ebene | Variablen wie `m_vis`, `pt_1`, `eta_1` | Kategorien wie `DM0`, `DM1`, `DM1011` |
| Inhalt | Binnings für **33 Variablen** | **9 Kategorien**, jeweils mit `m_vis` |
| `m_vis`-Bins | 10 insgesamt | 10 pro Kategorie |
| `m_vis`-Bereich | ungefähr 14,7–1627 GeV | auf 30–160 GeV beschränkt |

Vereinfacht sieht Jans allgemeines Variablen-Binning so aus:

```yaml
m_vis:
  bins: [...]
pt_1:
  bins: [...]
```

Dein TauID-Binning enthält eine zusätzliche Kategorieebene:

```yaml
DM0:
  m_vis:
    bins: [...]
DM1:
  m_vis:
    bins: [...]
```

**Deine Datei hat das richtige Format für unseren aktuellen TauID-Ablauf.** Der [TauID-Lader](./smhtt_ul/config/shapes/tauid_measurement_binning.py:170) erwartet ausdrücklich:

```python
special_binning[Kategorie]["m_vis"]["bins"]
```

Der Unterschied entsteht also durch den Verwendungszweck: Jans geöffnete Datei enthält allgemeine Variablen-Binnings; wir erzeugen für die TauID-Messung eigene `m_vis`-Grenzen je Kategorie. Das ist keine grundsätzlich andere Anforderung des Jahres 2024.

> Jetzt erkläre mir step für step was der Control step im shell Skript macht und auf welche Dateien er zugreift

<details><summary>3 previous messages</summary>

> Ich gehe den `CONTROL`-Block Schritt für Schritt durch und verfolge die aufgerufenen Dateien bis zum Einlesen der Ntuples und zum Erstellen der Plots. Dabei prüfe ich auch, welche Teile im aktuellen Skript auskommentiert sind.
>
> <details><summary>Explored 5 files, 2 searches</summary>
>
> - Searched for `def |do_qcd|do_emb_tt|special|2024|lumi|open|ROOT\.TFile|output|rootfile|.json|.yaml|read` in `do_estimations.py`
> - Searched for `load_tauid|binning_tag|--binning-tag|control_plot_set|prepare_special_analysis|write|output_file|run_locally|get_nominal_datasets|pickle|path_output|category` in `produce_shapes_tauid_es.py`
> - Read `./tau_id_es_measurement/emb_tau_id_sfs_ul.sh`
> - Read `./utils/setup_shapes.sh`
> - Read `./make_sfs_18.sh`
> - Read `./shapes/produce_shapes_tauid_es.py`
> - Read `./config/shapes/file_names.py`
>
> </details>
>
> `CONTROL` hat drei Hauptaufgaben: Histogramme füllen, daraus QCD- und Embedding-Top-Variationen ergänzen und anschließend Plots zeichnen. Die zwei Kategorien im Shellblock begrenzen nur die Plots. Für 2024 sind der Sampleimport und die Eingabepfade im CONTROL-Aufruf noch nicht so angepasst wie im BINNING-Aufruf.
</details>

**Der CONTROL-Schritt soll aus deinen Ntuples Histogramme erzeugen, Untergrundschätzungen ergänzen und anschließend Daten und Vorhersage vergleichen.** Der Block beginnt in [emb_tau_id_sfs_ul.sh:129](./smhtt_ul/tau_id_es_measurement/emb_tau_id_sfs_ul.sh:129).

Ich beschreibe den aktuellen Code. Für einen 2024-Lauf fehlen noch einige Anpassungen, die ich am Ende nenne.

1. **ROOT und die Arbeitsumgebung laden**

   ```bash
   source utils/setup_root.sh
   ```

   [setup_root.sh](./smhtt_ul/utils/setup_root.sh) lädt die LCG-Umgebung von CVMFS. Dadurch stehen Python, ROOT und die benötigten Bibliotheken zur Verfügung.

   Bereits vorher hat [setup_ul_samples.sh](./smhtt_ul/utils/setup_ul_samples.sh) die Pfade zu deinen Ntuples und XSEC-Friends gesetzt.

2. **Kanal und später zu zeichnende Kategorien festlegen**

   ```bash
   all_categories=("DM0_PT20_40" "Inclusive")
   CHANNELS=('mt')
   ```

   Es wird ausschließlich der **μτ-Kanal** verarbeitet.

   Gezeichnet werden später:

   - `DM0_PT20_40`: Zerfallsmodus 0 und Tau-\(p_T\) zwischen 20 und 40 GeV.
   - `Inclusive`: alle Ereignisse, die die gemeinsame μτ-Auswahl erfüllen.

   **Diese Liste begrenzt nur die späteren Plots.** Die Histogrammproduktion verwendet alle aktiven Kategorien aus der Python-Konfiguration.

3. **Ausgabeverzeichnisse vorbereiten**

   ```bash
   source utils/setup_shapes.sh ...
   ```

   [setup_shapes.sh:13](./smhtt_ul/utils/setup_shapes.sh:13) setzt die Ausgabepfade und erstellt die Verzeichnisse. Hier werden noch keine Ereignisse gelesen.

   Deine vorgesehene Histogrammdatei ist:

   ```text
   output/shapes_ctrl/tauid_2024C_mt_all_revised_v1/
     2024-First_try_Run3_2024C/Tight/VVLoose/mt/m_vis.root
   ```

4. **Ntuples einlesen und Histogramme füllen**

   Der Aufruf ab [Shellzeile 139](./smhtt_ul/tau_id_es_measurement/emb_tau_id_sfs_ul.sh:139) startet:

   ```text
   shapes/produce_shapes_tauid_es.py
   ```

   Dieses Programm verwendet insbesondere folgende Dateien:

   | Datei | Aufgabe |
   |---|---|
   | [file_names.py](./smhtt_ul/config/shapes/file_names.py) | Legt fest, welche Samples zu Daten, EMB, DY, TT, ST, VV und W gehören |
   | [channel_selection.py](./smhtt_ul/config/shapes/channel_selection.py) | Definiert Trigger, Isolation, Working Points und weitere Ereignisschnitte |
   | [process_selection.py](./smhtt_ul/config/shapes/process_selection.py) | Definiert Prozessaufteilungen und Ereignisgewichte |
   | [tauid_measurement_binning.py](./smhtt_ul/config/shapes/tauid_measurement_binning.py) | Definiert Kategorien und lädt ihre Bin-Grenzen |
   | [Deine Binning-YAML](./smhtt_ul/config/gof_binning/binning_2024_mt_First_try_Run3_2024C.yaml) | Enthält die berechneten `m_vis`-Grenzen |

   Die eigentlichen Ereignisse kommen aus ROOT-Dateien unter:

   ```text
   .../CROWNRun/2024/<Sample>/mt/
   ```

   Für MC werden zusätzlich die XSEC-Friends unter `CROWNFriends/xsec/` angehängt.

   Für jedes ausgewählte Ereignis wird `m_vis` berechnet beziehungsweise ausgelesen und der passende Histogrammbin gefüllt:

   - Daten werden gezählt.
   - MC erhält unter anderem Luminositäts-, Generator- und Korrekturgewichte.
   - Embedding erhält seine vorgesehenen Embedding- und Myongewichte.

   Für `DM0_PT20_40` werden deine zehn berechneten Bins verwendet. **`Inclusive` fehlt in deiner YAML-Datei und bekommt deshalb das Standardbinning** mit 24 Bins von 30 bis 150 GeV.

   Zusätzlich entstehen Same-Sign- und Anti-Isolations-Kontrollregionen. `--skip-systematic-variations` überspringt die systematischen Variationen, aber nicht diese Kontrollregionen.

5. **QCD und Embedding-Top-Variationen ergänzen**

   Anschließend startet [do_estimations.py](./smhtt_ul/shapes/do_estimations.py):

   ```bash
   python shapes/do_estimations.py ... --do-qcd --do-emb-tt ...
   ```

   Dieses Programm öffnet **die gerade erzeugte `m_vis.root`** und ergänzt darin weitere Histogramme. Es liest dafür keine Ntuples erneut ein.

   **QCD:** Aus Daten mit gleichnamigen Ladungen wird die erwartete übrige Vorhersage abgezogen:

   \[
   QCD_\mathrm{OS}\approx R_\mathrm{OS/SS}
   \left(\mathrm{Daten}_\mathrm{SS}-\mathrm{andere\ Prozesse}_\mathrm{SS}\right).
   \]

   Für 2024 verwendet der aktuelle Code \(R_\mathrm{OS/SS}=1\). Das ist eine eingestellte Annahme.

   **Embedding-Top-Variationen:** Es werden zusätzliche Histogramme mit

   \[
   EMB_\mathrm{Up/Down}=EMB\pm0{,}1\cdot TTT
   \]

   angelegt. Die Variation beträgt also 10 % der verwendeten Top-Komponente.

6. **Kontrollplots zeichnen**

   Für die beiden Shell-Kategorien wird [plot_shapes_control_es_shifts.py](./smhtt_ul/plotting/plot_shapes_control_es_shifts.py) aufgerufen.

   Der Plotter liest die Histogramme aus `m_vis.root` und zeichnet:

   - Datenpunkte;
   - die gestapelte Vorhersage;
   - darunter das Verhältnis Daten/Vorhersage.

   `--normalize-by-bin-width` bedeutet **Ereignisse pro GeV**. Das ist bei unterschiedlich breiten Bins wichtig.

   Die PDF- und PNG-Dateien sollen hier landen:

   ```text
   output/plots/First_try_Run3_2024C/shapes_ctrl/Tight/VVLoose/
   ```

**Zum aktuellen Stand:** CONTROL ist für 2024 noch nicht vollständig nachgezogen:

- Der Histogrammproduzent importiert weiterhin `file_names.py`, die keinen 2024-Eintrag besitzt. Dein erfolgreicher BINNING-Lauf verwendete separat `file_names_2024C_revised.py`.
- CONTROL übergibt noch vollständige `root://`-URLs. Der aktuelle Leser benötigt hier die `/store/...`-Pfade, wie bereits beim BINNING korrigiert.
- Im Plot-Schritt passen die Dumbledraw-Parserargumente und die Jahresbeschriftung noch nicht zum aktuellen 2024-Aufruf.

Außerdem sind `--special-analysis "TauID_ES"` und `--apply-tauid` auskommentiert. **Der aktuelle CONTROL-Aufruf erzeugt daher keine Tau-Energieshift-Serie und wendet den optionalen Embedding-Tau-ID-SF nicht an.**

Ich habe nur gelesen und nichts verändert.

> Okay dann sag mir was zu ändern ist damit es für uns läuft

<details><summary>9 previous messages</summary>

> Für den ersten CONTROL-Lauf gehe ich von nominalen μτ-Histogrammen für 2024C aus. Ich prüfe die nötigen Änderungen am Histogrammproduzenten, an der Untergrundschätzung und am Plotter und gebe dir danach konkrete Stellen zum Anpassen. Ich ändere nichts.
>
> Ich will es mit allen variations machen
>
> Dann berücksichtige ich sowohl die systematischen Up/Down-Variationen als auch den Tau-Energiescan. Ich prüfe, welche davon der Code für 2024 bereits unterstützt und welche Eingaben dafür nötig sind. Nur `--skip-systematic-variations` zu entfernen reicht dafür möglicherweise nicht.
>
> <details><summary>Explored 9 files, 3 searches, 2 lists, ran 2 commands</summary>
>
> <details><summary>Explored 3 files, 3 searches, a list</summary>
>
> - Read `./shapes/produce_shapes_tauid_es.py`
> - Searched for `emb|TauES|tau_es|Shift|2024|muonId|muonIso|singleMuon|pileup|puweight|MET|jes` in `variations.py`
> - Listed files in `embedding`
> - Searched for `^def |^class |2024|2018|Era|era|tes|es_|embedding|emb_` in `variations.py`
> - Searched for `^def add_tauES|validation_dataset_name|ESvariation|tauES` in `utils.py`
> - Read `./tau_id_es_measurement/emb_tau_id_sfs_ul.sh`
> - Read `./config/shapes/ntuple_processor_config_helper.py`
>
> </details>
>
> - Ran `ls validation_database/First_try_Run3_2024C; rg -n 'EMBtauESshift|CMS_pileup|singleMuonTriggerSF|tauES|tau_es|muonId' validation_database/First_try_Run3_2024C/*EMB* | head -n 60`
>
> <details><summary>Explored 8 files, a list</summary>
>
> - Read `./analysis_configurations/tau/tau_embedding_settings_SFs.py`
> - Read `./analysis_configurations/tau/variations.py`
> - Listed files in `CROWNBuild`
> - Read `./shapes/utils.py`
> - Read `./shapes/produce_shapes_tauid_es.py`
> - Read `./config/shapes/variations.py`
> - Read `./ntuple_processor/booking.py`
> - Read `./config/shapes/variations.py`
> - Read `./analysis_configurations/tau/tau_embedding_settings_SFs.py`
>
> </details>
>
> - Ran `sed -n '1,33p' validation_database/First_try_Run3_2024C/2024_mt_EMB.yaml; python3 - <<'PY'
> from pathlib import Path
> import yaml
> for path in sorted(Path('validation_database/First_try_Run3_2024C').glob('2024_mt_*.yaml')):
>     data = yaml.safe_load(path.read_text())
>     print(path.name, 'root keys:', list(data)[:8])
>     for key, value in data.items():
>         if isinstance(value, dict):
>             print(' ', key, 'subkeys:', list(value)[:8])
>         elif isinstance(value, list):
>             print(' ', key, 'list length:', len(value))
> PY`
>
> </details>
>
> Für die verfügbaren Variationen gibt es jetzt konkrete Daten: Der Validierungscache enthält alle 200 Punkte deines ES-Rasters. Viele systematische Variationen heißen in den 2024-Ntuples aber anders als im bisherigen Auswertecode. Außerdem habe ich zwei Fehler im ES-Codepfad gefunden, die beim nominalen Binning noch nicht ausgeführt wurden.
>
> <details><summary>Explored 4 files, 2 searches</summary>
>
> - Read `./ntuple_processor/utils/_booking.py`
> - Searched for `^class ReplaceVariable|def __init__|def create|return` in `variations.py`
> - Read `./shapes/utils.py`
> - Read `./analysis_configurations/tau/tau_embedding_settings_SFs.py`
> - Read `./analysis_configurations/tau/tau_embedding_settings_SFs.py`
> - Searched for `lhe|ps|pdf|scale` in `2024_mt_DY.yaml`
>
> </details>
>
> Die fünf MC-Gruppen haben laut Cache dieselben 156 systematischen Variationen; Embedding hat zusätzlich zum ES-Scan zehn Myon-Variationen. Eine 2024-spezifische Buchung kann diese vorhandenen Namen direkt verwenden. Auch für Dumbledraw habe ich eine passende Version gefunden, die die ES-Prozesse und die benötigten Legendentexte unterstützt.
>
> <details><summary>Explored 3 files, ran a command</summary>
>
> <details><summary>Explored 3 files</summary>
>
> - Read `./shapes/utils.py`
> - Read `./ntuple_processor/variations.py`
> - Read `./plotting/plot_shapes_control_es_shifts.py`
>
> </details>
>
> - Ran `python3 - <<'PY'
> import ast
> from pathlib import Path
> path = Path('shapes/produce_shapes_tauid_es.py')
> source = path.read_text()
> block = '''            if args.era == "2024":
>                 for process in sorted(simulatedProcsDS[channel] | embS):
>                     units = nominals[args.era]["units"][channel][process]
>                     native_shifts = units[0].dataset.quantities_per_vars
>                     _book_histogram(
>                         processes={process},
>                         variations=[
>                             ReplaceVariable(name, name)
>                             for name in sorted(native_shifts)
>                             if not name.startswith("EMBtauESshift_")
>                         ],
>                     )
>                 _book_histogram(
>                     processes={"ttt", "ttl", "ttj"} & procS,
>                     variations=[variations.top_pt],
>                 )
>                 _book_histogram(
>                     processes=jetFakesDS[channel],
>                     variations=[variations.jet_to_tau_fake],
>                 )
>                 continue
> '''
> anchor = '        if not args.skip_systematic_variations:\n'
> assert source.count(anchor) == 1
> proposal = source.replace(anchor, anchor + block)
> proposal = proposal.replace('                categorization,\n                additional_emb_procS,', '                categorizations[0],\n                additional_emb_procS,')
> compile(proposal, str(path), 'exec')
> print('Proposed 2024 booking branch compiles inside existing channel loop; no files changed.')
> module = ast.parse(Path('ntuple_processor/utils/_booking.py').read_text())
> cls = next(node for node in module.body if isinstance(node, ast.ClassDef) and node.name == 'Dataset')
> namespace = {}
> exec(compile(ast.Module(body=[cls], type_ignores=[]), '<dataset class audit>', 'exec'), namespace)
> Dataset = namespace['Dataset']
> base = Dataset('EMB', [], {'EMBtauESshift_0p2': ['m_vis']})
> shifted = Dataset('emb0p2', base.ntuples, quantities_per_vars=base.quantities_per_vars)
> assert shifted.name == 'emb0p2' and base.name == 'EMB'
> assert shifted.ntuples is base.ntuples and shifted.quantities_per_vars is base.quantities_per_vars
> print('Proposed ES dataset reuse preserves base and reuses validated inputs.')
> PY`
>
> </details>
>
> Wenn du jeden vorhandenen ES-Punkt verwenden willst, muss die Schrittweite von `0.2` auf `0.1` wechseln. Damit sind es 400 Verschiebungen plus nominales Embedding. Die geprüfte Dumbledraw-Version unterstützt dieses Raster. Ich stelle dir die nötigen Änderungen nach Dateien zusammen; die Variationen werden in der ROOT-Datei gespeichert, während der normale Kontrollplot zunächst die nominale Vorhersage zeigt.
</details>

**Dann müssen wir die vorhandenen 2024-Systematiken und den vollständigen ES-Scan aktivieren.** Ich habe im Validierungscache gefunden:

- **156 systematische Variationen je MC-Gruppe**;
- **400 Embedding-ES-Punkte** von −20 bis +20 in 0,1er-Schritten;
- **10 weitere Embedding-Variationen** für Myon-ID, Isolation und Trigger.

Dafür sind folgende Änderungen nötig. Ich habe nichts verändert.

1. **Die 2024C-Sampleliste im Histogrammproduzenten verwenden**

   In [produce_shapes_tauid_es.py:25](./smhtt_ul/shapes/produce_shapes_tauid_es.py:25) ersetzen:

   ```python
   from config.shapes.file_names_2024C_revised import files
   ```

2. **Alle vorhandenen ES-Punkte auswählen**

   In [make_sfs_18.sh:17](./smhtt_ul/make_sfs_18.sh:17) die TES-Schrittweite ändern:

   ```bash
   0.1 \
   ```

   Die Grenzen `20.0` und `-20.0` bleiben die Grenzen des vorhandenen Rasters. Mit `0.2` würdest du jeden zweiten Punkt verwenden.

3. **Den CONTROL-Produzentenaufruf anpassen**

   Den Python-Aufruf ab [Shellzeile 139](./smhtt_ul/tau_id_es_measurement/emb_tau_id_sfs_ul.sh:139) ersetzen durch:

   ```bash
   python shapes/produce_shapes_tauid_es.py \
       --channels "${CHANNEL}" \
       --directory "${KINGMAKER_BASEDIR_PATH}" \
       --${CHANNEL}-friend-directory "${XSEC_FRIENDS_PATH}" \
       --era "${ERA}" \
       --num-processes 6 --num-threads 12 \
       --vs-jet-wp "${WP}" \
       --vs-ele-wp "${WP_VSe}" \
       --vs-mu-wp "${WP_VSmu}" \
       --optimization-level 2 \
       --control-plot-set "${VARIABLES}" \
       --output-file "${shapes_rootfile_ctrl}" \
       --validation-tag "${TAG}" --binning-tag "${BIN_TAG}" \
       --special-analysis TauID_ES \
       --tes_precision "${TES_precision}" \
       --es-up "${ES_up}" --es-down "${ES_down}" \
       --xrootd
   ```

   Damit werden die richtigen Eingabepfade verwendet und der ES-Scan aktiviert. `--skip-systematic-variations` entfällt.

   **`--apply-tauid` weiterhin weglassen**, damit der zusätzliche Embedding-Tau-ID-SF vor seiner Messung nicht angewendet wird.

   `shapes_rootfile_ctrl` kann auch die vollständigen Variationen enthalten. Diese Variable bestimmt den Speicherort.

4. **Den ES-Codepfad reparieren**

   In [produce_shapes_tauid_es.py:586](./smhtt_ul/shapes/produce_shapes_tauid_es.py:586) ist `categorization` in dieser Funktion nicht definiert. Ersetze dieses Argument durch:

   ```python
   categorizations[0],
   ```

   Das passt zu deinem aktuellen `VARIABLES="m_vis"`.

   In [shapes/utils.py](./smhtt_ul/shapes/utils.py) zusätzlich importieren:

   ```python
   from ntuple_processor.utils import Dataset
   ```

   In `add_tauES_datasets()` den bisherigen `dataset_from_crownoutput(...)`-Aufruf durch Folgendes ersetzen:

   ```python
   base = nominals[era]["datasets"][channel]["EMB"]
   dataset = Dataset(
       processname,
       base.ntuples,
       quantities_per_vars=base.quantities_per_vars,
   )
   ```

   Damit werden die bereits validierten Embedding-Dateien wiederverwendet. Der bisherige Aufruf enthält außerdem das von deiner Bibliotheksversion nicht unterstützte Argument `validation_dataset_name`.

   In derselben Datei, in `book_tauES_histograms()` bei [Zeile 268](./smhtt_ul/shapes/utils.py:268), ersetzen:

   ```python
   rf"\b({exp})\b",
   ```

   durch:

   ```python
   rf"\b({quant})\b",
   ```

   Dadurch werden die einzelnen Variablen in den Kontrollregionsschnitten korrekt auf ihre ES-verschobenen Zweige umgestellt.

5. **Die tatsächlichen 2024-Systematiknamen buchen**

   Die bisherigen Namen wie `PileUpUp`, `jesUncTotalUp` oder `tauEsDM0Up` fehlen in deinen 2024-Ntuples. Dort heißen sie beispielsweise `CMS_pileup_2024Up` und `CMS_scale_j_TotalUp`.

   Füge in [produce_shapes_tauid_es.py:715](./smhtt_ul/shapes/produce_shapes_tauid_es.py:715) **direkt unter**

   ```python
           if not args.skip_systematic_variations:
   ```

   diesen Block ein:

   ```python
               if args.era == "2024":
                   for process in sorted(simulatedProcsDS[channel] | embS):
                       units = nominals[args.era]["units"][channel][process]
                       native_shifts = units[0].dataset.quantities_per_vars

                       _book_histogram(
                           processes={process},
                           variations=[
                               ReplaceVariable(name, name)
                               for name in sorted(native_shifts)
                               if not name.startswith("EMBtauESshift_")
                           ],
                       )

                   _book_histogram(
                       processes={"ttt", "ttl", "ttj"} & procS,
                       variations=[variations.top_pt],
                   )
                   _book_histogram(
                       processes=jetFakesDS[channel],
                       variations=[variations.jet_to_tau_fake],
                   )
                   continue
   ```

   Die vorhandenen Buchungen stehen danach weiterhin darunter. Das `continue` überspringt sie für 2024, damit die nicht vorhandenen Run-2-Namen nicht zusätzlich angefordert werden.

   Die ES-Punkte werden separat als Prozesse wie `embminus0p1` erzeugt. Deshalb werden sie hier ausgeschlossen. Die zusätzlichen Top-\(p_T\)- und Jet→Tau-Fake-Variationen werden durch Gewichtsformeln erzeugt und separat gebucht.

6. **Die Hintergrundschätzung auf den ES-Scan einstellen**

   Den Aufruf von `do_estimations.py` im CONTROL-Block ergänzen:

   ```bash
   python shapes/do_estimations.py \
       -e "${ERA}" -i "${shapes_rootfile_ctrl}" \
       --do-qcd --do-emb-tt \
       -s TauID_ES \
       --tes_precision "${TES_precision}" \
       --es-up "${ES_up}" --es-down "${ES_down}"
   ```

   Mit `-s TauID_ES` verarbeitet die Embedding-Top-Schätzung auch die ES-Prozesse.

7. **Die passende Dumbledraw-Version verwenden und den Plotter ergänzen**

   Aus `smhtt_ul`:

   ```bash
   git -C Dumbledraw fetch origin
   git -C Dumbledraw switch --detach 4e990a92e3f4469ed981c99cc94f97a78755dc15
   ```

   Diese geprüfte Version unterstützt den vorhandenen Parseraufruf, alle 400 ES-Prozessnamen und die benötigten Legendentexte.

   In [plot_shapes_control_es_shifts.py:219](./smhtt_ul/plotting/plot_shapes_control_es_shifts.py:219) die Single-Top-Beiträge ergänzen:

   ```python
   bkg_processes = [
       "QCDEMB", "VVJ", "TTJ", "STJ", "ZJ", "W",
       "VVL", "TTL", "STL", "ZL", "EMB",
   ]
   ```

   Im `AN_dict` entsprechend:

   ```python
   "jetFMC": ["VVJ", "TTJ", "STJ", "ZJ", "W"],
   "lepF": ["VVL", "TTL", "STL", "ZL"],
   ```

   Bei der Jahresbeschriftung vor dem abschließenden `else` ergänzen:

   ```python
   elif args.era in {"2024", "Run2024", "2024C", "Run2024C"}:
       plot.DrawLumi("7.25 fb^{-1} (2024C, 13.6 TeV)")
   ```

Nach diesen Anpassungen zunächst die Syntax prüfen:

```bash
python3 -m py_compile shapes/produce_shapes_tauid_es.py shapes/utils.py plotting/plot_shapes_control_es_shifts.py
```

Wenn das erfolgreich ist:

```bash
sh make_sfs_18.sh CONTROL
```

**Alle diese Variationen werden in der ROOT-Datei gespeichert.** Die normalen Kontrollplots zeigen weiterhin die nominale Vorhersage. Der Code erzeugt die Variationen einzeln; er berechnet nicht automatisch jede Kombination aus ES und Systematik oder eine eigene QCD-Schätzung für jede Variation.

Die Vorschläge wurden anhand des Codes und des vorhandenen Validierungscaches geprüft. Ein vollständiger ROOT-Lauf wurde noch nicht durchgeführt.

> was oist hiermit gemeint :         #### Shape production:
>         # Use "shapes_rootfile_ctrl" for ctrl shapes or "shapes_rootfile" for full shape productio

**„Shapes“ sind hier die Histogramme.** Der Kommentar unterscheidet zwei vorgesehene Speicherorte:

```text
shapes_rootfile_ctrl → output/shapes_ctrl/.../m_vis.root
shapes_rootfile      → output/shapes/.../m_vis.root
```

Die Variablen werden in [setup_shapes.sh:13](./smhtt_ul/utils/setup_shapes.sh:13) definiert. Mit

```bash
--output-file "${shapes_rootfile_ctrl}"
```

wählst du, **wo die erzeugten Histogramme gespeichert werden**.

**Der Wechsel auf `shapes_rootfile` aktiviert keine zusätzlichen Variationen.** Welche Histogramme entstehen, bestimmen die übrigen Optionen, etwa `--special-analysis TauID_ES` und das Weglassen von `--skip-systematic-variations`.

Für deinen **CONTROL-Lauf mit allen Variationen** kannst du `shapes_rootfile_ctrl` verwenden. Die anschließende Untergrundschätzung und der Plotter lesen bereits diese Datei.

Falls du stattdessen `shapes_rootfile` verwendest, müssen auch diese nachfolgenden Aufrufe auf dieselbe Datei zeigen.

> was ist SS und OS

**SS und OS beschreiben die elektrischen Ladungen des Myons und des Tau-Kandidaten** in deinem μτ-Kanal:

| | Bedeutung | Beispiel | Schnitt |
|---|---|---|---|
| **OS** | *Opposite Sign*: entgegengesetzte Ladungen | \(\mu^+\,\tau_h^-\) | `q_1 * q_2 < 0` |
| **SS** | *Same Sign*: gleiche Ladungen | \(\mu^+\,\tau_h^+\) | `q_1 * q_2 > 0` |

**Deine eigentliche Messauswahl verwendet OS.** Beim Prozess \(Z\to\tau^+\tau^-\), mit einem Tau-Zerfall zum Myon, erwartet man entgegengesetzte Ladungen.

**SS dient als Kontrollregion für den QCD-Untergrund**, bei dem beispielsweise ein Jet als Tau rekonstruiert wird. Von den SS-Daten zieht das Tool die erwarteten anderen Prozesse ab und schätzt daraus den QCD-Beitrag in der OS-Region.

> was ist hiermit :         if args.special_analysis == "TauES":
>             additional_emb_procS = set()
>             aranged_es = np.arange(2.5, -2.5 - args.tes_precision, -args.tes_precision).round(2).tolist()
>             tauESvariations = [x for x in aranged_es if x != 0.0]    # Nominal is produced extra
>             shape_utils.add_tauES_datasets(
>                 args.era,
>                 channel,
>                 friend_directories,
>                 files,
>                 args.directory,
>                 nominals,
>                 tauESvariations,
>                 [
>                     channel_selection(channel, args.era, args.special_analysis, args.vs_jet_wp, args.vs_ele_wp, args.vs_mu_wp),
>                     selection.ZTT_embedded(channel, args.era, args.apply_tauid, args.vs_jet_wp, args.vs_ele_wp, args.vs_mu_wp),
>                 ],
>                 categorization,
>                 additional_emb_procS,
>                 xrootd=args.xrootd,
>                 validation_tag=args.validation_tag,
>             )

**Dieser Block gehört ausschließlich zum Modus `TauES`.** Bei deinem geplanten Aufruf mit

```bash
--special-analysis TauID_ES
```

wird er übersprungen. Dafür ist der darunterliegende `elif`-Zweig für `TauID` beziehungsweise `TauID_ES` zuständig.

Der gezeigte Block macht Folgendes:

1. **Neue Prozessnamen sammeln**
   ```python
   additional_emb_procS = set()
   ```
   Darin sammelt der Helfer die zusätzlichen Embedding-Prozesse, beispielsweise `emb2p5` und `embminus2p5`.

2. **Ein festes ES-Raster erzeugen**
   ```python
   np.arange(2.5, -2.5 - args.tes_precision, -args.tes_precision)
   ```
   Hier werden Verschiebungen zwischen **+2,5 % und −2,5 %** angefordert. Die Schrittweite kommt aus `tes_precision`.

   **Deine Einstellungen `--es-up 20` und `--es-down -20` werden in diesem Zweig nicht benutzt.**

3. **Den Nullpunkt herausnehmen**
   ```python
   tauESvariations = [x for x in aranged_es if x != 0.0]
   ```
   Das unverschobene Embedding wird separat als nominaler Prozess erzeugt.

4. **Histogrammprozesse für die Verschiebungen vorbereiten**

   `add_tauES_datasets()` verbindet die bereits vorhandenen ES-verschobenen Ntuple-Zweige mit der Ereignisauswahl, den Embedding-Gewichten und den Kategorien. Es erzeugt dabei keine neuen Ntuples.

**Für deinen vollständigen Scan müssen wir den `TauID_ES`-Zweig darunter anpassen.** Dort werden `args.es_up` und `args.es_down` verwendet.

Zum gefundenen Namensfehler: Für dein einzelnes `m_vis` gehört auch an die gezeigte Stelle statt `categorization`:

```python
categorizations[0],
```

> was hat der Fehler davor gemacht ?

**Der Fehler mit `categorization` hätte den Lauf abgebrochen**, sobald dieser ES-Zweig erreicht wird.

In `main()` existiert die Liste:

```python
categorizations = [...]
```

Beim Aufruf wurde aber der andere Name verwendet:

```python
categorization
```

Dieser ist dort nicht definiert. Python würde deshalb melden:

```text
NameError: name 'categorization' is not defined
```

Der Helfer `add_tauES_datasets()` würde gar nicht aufgerufen. Die anschließende Histogrammproduktion, Untergrundschätzung und Plot-Erstellung würden nicht erreicht.

**Beim erfolgreichen BINNING-Lauf wurde dieser Codepfad nicht ausgeführt.** Deshalb ist der Fehler dort nicht aufgefallen.

Mit

```python
categorizations[0]
```

übergibst du die Kategorisierung für deine erste und derzeit einzige Variable `m_vis`. **Sie enthält alle definierten DM-Kategorien.**

> warum nur das : base = nominals[era]["datasets"][channel]["EMB"] dataset = Dataset(     processname,     base.ntuples,     quantities_per_vars=base.quantities_per_vars, ) der Befehl vorher war viel länger

<details><summary>5 previous messages</summary>

> Context compaction
>
> Source: automatic
> Status: completed
>
> Ich schaue mir den bisherigen Aufruf und `Dataset` an, damit ich dir genau erklären kann, welche Arbeit schon vorher erledigt wurde.
>
> <details><summary>Explored 3 searches</summary>
>
> - Searched for `def add_tauES_datasets` in `utils.py`
> - Searched for `datasets.*EMB|dataset_from_crownoutput|quantities_per_vars` in `produce_shapes_tauid_es.py`
> - Searched for `^class Dataset|^def dataset_from_crownoutput` in `_booking.py`
>
> </details>
>
> <details><summary>Explored 3 files</summary>
>
> - Read `./smhtt_ul/ntuple_processor/utils/_booking.py`
> - Read `./smhtt_ul/shapes/produce_shapes_tauid_es.py`
> - Read `./smhtt_ul/ntuple_processor/booking.py`
>
> </details>
>
> <details><summary>Explored 2 files</summary>
>
> - Read `./smhtt_ul/shapes/produce_shapes_tauid_es.py`
> - Read `./smhtt_ul/ntuple_processor/booking.py`
>
> </details>
</details>

**Weil der lange Aufruf die Dateiinformationen erst zusammenstellen musste. Diese Arbeit wurde für das nominale Embedding bereits erledigt.** Wir verwenden das Ergebnis wieder.

Der bisherige Aufruf `dataset_from_crownoutput(...)` braucht deshalb viele Angaben: Samples, Jahr, Kanal, Verzeichnis, Friends und XRootD-Einstellung. Daraus erstellt er ein `Dataset`.

Der kurze Block macht Folgendes:

```python
base = nominals[era]["datasets"][channel]["EMB"]
```

Das holt das bereits vorbereitete EMB-Dataset für dein Jahr und deinen Kanal.

```python
dataset = Dataset(
    processname,
    base.ntuples,
    quantities_per_vars=base.quantities_per_vars,
)
```

Das erstellt eine neue Dataset-Beschreibung mit:

- **`processname`**: einem eigenen Namen für die Verschiebung, beispielsweise `emb0p1`.
- **`base.ntuples`**: denselben Dateipfaden, Baumangaben und zugeordneten Friends.
- **`base.quantities_per_vars`**: derselben Information darüber, welche Größen für welche Variation vorhanden sind.

**Die Energieverschiebung passiert erst im anschließenden Code** in [utils.py](./smhtt_ul/shapes/utils.py:208). Dort wird beispielsweise für +0,1 %:

```text
m_vis → m_vis__EMBtauESshift_0p1
```

Damit entstehen aus denselben Ereignissen eigene Histogramme mit den verschobenen Größen.

Der kurze Block genügt hier also, weil nominales Embedding und ES-Variationen **dieselben ROOT-Dateien verwenden**. Die unterschiedlichen Energien stehen bereits als zusätzliche Branches darin. Die Dateien müssen dafür nicht erneut gesucht und beschrieben werden.

> Kann ich das alte nicht verwenden ?

<details><summary>2 previous messages</summary>

> Ich prüfe, ob du den alten Aufruf mit einer kleinen Änderung behalten kannst und was er dann bei jeder ES-Variation erneut macht.
>
> <details><summary>Explored 3 files</summary>
>
> - Read `./smhtt_ul/shapes/utils.py`
> - Read `./smhtt_ul/ntuple_processor/booking.py`
> - Read `./smhtt_ul/ntuple_processor/booking.py`
>
> </details>
</details>

**Ja, du kannst den langen Aufruf behalten.** Entferne darin diese Zeile:

```python
validation_dataset_name="EMB",
```

Deine aktuelle `ntuple_processor`-Version unterstützt dieses Argument nicht. Unverändert würde der Aufruf deshalb mit folgendem Fehler abbrechen:

```text
TypeError: dataset_from_crownoutput() got an unexpected
keyword argument 'validation_dataset_name'
```

**Der restliche Aufruf kann stehen bleiben.** Die ES-Verschiebungen werden anschließend genauso über die verschobenen Branches ausgewählt.

Der Unterschied zur kurzen Variante betrifft die Vorbereitung: Für jeden Prozessnamen, beispielsweise `emb0p1`, sucht der alte Aufruf eine eigene Validierungsdatei. Fehlt sie, untersucht er dieselben EMB-Dateien erneut. Bei vielen ES-Punkten kostet das Zeit. **Auch `validate_samples=False` verhindert diese Prüfung in der vorhandenen Implementierung nicht.**

Die kurze Variante verwendet die bereits vorbereiteten Dateiinformationen wieder. Sie ist hier eine Vereinfachung; für die physikalische Berechnung kannst du auch den entsprechend korrigierten langen Aufruf verwenden.

> Macht der neue Aufruf das gleiche wie der Alte ?

**Ja, für euren ES-Scan macht der neue Aufruf funktional dasselbe wie der korrigierte alte Aufruf**, solange dieselben EMB-Dateien und Friends verwendet werden.

Beide stellen ein Dataset bereit mit:

- einem eigenen Namen für die ES-Verschiebung, etwa `emb0p1`,
- denselben Eingabedateien und Friends,
- derselben Information über die verfügbaren Variationen.

Der Unterschied ist die Vorbereitung: Der alte Aufruf ermittelt diese Informationen erneut. Der neue übernimmt sie vom bereits vorbereiteten EMB-Dataset.

**Die eigentliche Energieverschiebung erfolgt bei beiden erst danach**, wenn der Code beispielsweise `m_vis__EMBtauESshift_0p1` auswählt. Bei identischen Eingaben und gleichem anschließendem Code ergeben sich dieselben Histogramme.

> validiert der neue auch ?

**Der neue `Dataset(...)`-Aufruf validiert selbst nicht. Er verwendet die bereits vorbereiteten und geprüften EMB-Dateiinformationen.**

Die Validierung passiert vorher, wenn `get_nominal_datasets()` das normale EMB-Dataset aufbaut. Dabei ruft es `dataset_from_crownoutput(...)` auf. Dieser Reader:

- prüft die ROOT-Dateien, wenn noch keine Validierungsdatei existiert,
- oder übernimmt das gespeicherte Validierungsergebnis aus dem Cache.

Der neue Aufruf verwendet dieses Ergebnis anschließend für alle ES-Punkte wieder.

**Damit bleibt die Validierung erhalten, ohne dieselben Dateien für jeden ES-Punkt erneut zu prüfen.** Bei vorhandenem Cache erfolgt allerdings auch beim nominalen Aufbau keine vollständige erneute Prüfung der Dateiinhalte.

> wurde voher also doppelt validiert ?

**Ja, beim korrigierten alten Aufruf wurden dieselben Dateien mehrfach validiert, sofern die jeweiligen Cachedateien noch fehlten:**

1. Zuerst beim Aufbau des nominalen EMB-Datasets.
2. Anschließend erneut für jeden ES-Prozess, etwa `emb0p1`, `emb0p2` usw., weil jeder Name eine eigene Cachedatei bekommt.

Bei vielen ES-Punkten konnte das entsprechend viele Wiederholungen verursachen. Existierten diese Cachedateien bereits, wurden ihre gespeicherten Ergebnisse geladen.

**Der neue Aufruf übernimmt für alle ES-Punkte das Validierungsergebnis des nominalen EMB-Datasets.**

Der ursprünglich unveränderte Aufruf mit `validation_dataset_name="EMB"` würde in deiner aktuellen Bibliotheksversion allerdings schon am unbekannten Argument abbrechen.

> Wieso am unbekannten Argument ?

Damit meine ich **den Parameternamen `validation_dataset_name`** in deinem alten Aufruf:

```python
dataset_from_crownoutput(
    ...,
    validation_dataset_name="EMB",
)
```

Du übergibst der Funktion damit die Anweisung: „Verwende `EMB` als Namen für die Validierung.“

Die Funktionsdefinition in [booking.py](./smhtt_ul/ntuple_processor/booking.py:319) besitzt aber **keinen Parameter mit diesem Namen**. Sie kennt beispielsweise `validation_tag` und `xrootd`.

Python ignoriert solche zusätzlichen Angaben nicht, sondern bricht ab:

```text
TypeError: ... got an unexpected keyword argument 'validation_dataset_name'
```

Deshalb muss diese Zeile bei Verwendung deiner aktuellen Bibliotheksversion entfernt werden. Das passiert bereits beim Funktionsaufruf, bevor dessen Dateisuche oder Validierung beginnt.

> aber man braucht das "Emb" doch oder

**Ja, `"EMB"` brauchen wir weiterhin, um die Embedding-Daten auszuwählen.** Entscheidend ist, wo es steht.

Im alten Aufruf bleibt diese Angabe erhalten:

```python
files[era][channel]["EMB"]
```

Sie bedeutet: „Nimm die Embedding-Samples dieses Jahres und Kanals.“

Diese zusätzliche Zeile hat eine andere Aufgabe:

```python
validation_dataset_name="EMB"
```

Sie sollte festlegen, **unter welchem Namen die Validierungsinformationen verwendet werden**. Dafür fehlt deiner Bibliotheksversion jedoch der entsprechende Parameter.

Beim kurzen Aufruf steckt das benötigte `"EMB"` hier:

```python
base = nominals[era]["datasets"][channel]["EMB"]
```

Damit holen wir das bereits vorbereitete Embedding-Dataset samt Dateiinformationen und Validierungsergebnis. **Die Embedding-Daten bleiben also vollständig dabei.**

> Aber funktioniert der alte aufruf dann richtig ?? wenn das "Emb" fehlt

**Ja, der alte Aufruf funktioniert nach Entfernen dieser einen Zeile weiterhin mit den Embedding-Daten.** `"EMB"` bleibt an den entscheidenden Stellen erhalten:

```python
files[era][channel]["EMB"]
```

Das wählt deine **Embedding-Dateien** aus. Auch die Friend-Auswahl bleibt bestehen:

```python
filter_friends("EMB", fdir)
```

Entfernt wird ausschließlich:

```python
validation_dataset_name="EMB",
```

Dadurch speichert der Reader die Validierung unter dem jeweiligen Prozessnamen, beispielsweise `emb0p1`, statt einen gemeinsamen Namen `"EMB"` zu verwenden.

**Die ausgewählten Ereignisse und ES-Branches bleiben gleich.** Der Nachteil ist die wiederholte Validierung derselben Dateien, wenn die einzelnen Cachedateien noch fehlen.

> passt das : #validation_dataset_name="EMB", nicht mehr in Benutzung, da es in dataset_from_crownoutput nicht mehr existiert

Ja, das passt. Durch `#` wird die gesamte Zeile zum Kommentar und das Argument nicht mehr übergeben.

Etwas präziser wäre:

```python
# In der verwendeten ntuple_processor-Version nicht unterstützt:
# validation_dataset_name="EMB",
```

Damit beschreibst du die aktuelle Schnittstelle, ohne vorauszusetzen, dass der Parameter früher vorhanden war.

> Okay habs geändert

Damit wird das nicht unterstützte Argument nicht mehr übergeben. Dein langer Aufruf verwendet weiterhin die **EMB-Dateien** und führt die Validierung unter dem jeweiligen ES-Prozessnamen aus beziehungsweise lädt dessen Cache.

> warum das : In derselben Datei, in `book_tauES_histograms()` bei [Zeile 268 (line 268)](./smhtt_ul/shapes/utils.py:268), ersetzen:
> ```css
> rf"\b({exp})\b",
> ```
>
> durch:
> ```css
> rf"\b({quant})\b",
> ```
>
> Dadurch werden die einzelnen Variablen in den Kontrollregionsschnitten korrekt auf ihre ES-verschobenen Zweige umgestellt

<details><summary>3 previous messages</summary>

> Ich schaue mir die Ersetzung und die Kontrollregionsschnitte an und zeige dir den Unterschied an einem Beispiel.
>
> <details><summary>Explored a file, 3 searches</summary>
>
> - Read `./smhtt_ul/shapes/utils.py`
> - Searched for `same_sign|opposite_sign|q_1|q_2|anti_iso|antiiso` in `variations.py`
> - Searched for `book_tauES_histograms\(` in `produce_shapes_tauid_es.py`
> - Searched for `pt_2.*EMBtauESshift_0p1|EMBtauESshift_0p1:` in `2024_mt_EMB.yaml`
>
> </details>
>
> <details><summary>Ran a command</summary>
>
> - Ran `python3 - <<'PY'
> import re
> shift = 'EMBtauESshift_0p1'
> examples = [
>     ('pt_2 > 20', ['pt_2']),
>     ('q_1*q_2>0', ['q_1', 'q_2']),
>     ('(id_tau_vsJet_Tight_2<0.5 && id_tau_vsJet_VLoose_2>0.5)', ['id_tau_vsJet_Tight_2', 'id_tau_vsJet_VLoose_2']),
> ]
> for expression, quantities in examples:
>     old, corrected = expression, expression
>     for quantity in quantities:
>         old = re.sub(rf'\b({old})\b', f'{quantity}__{shift}', old)
>         corrected = re.sub(rf'\b({quantity})\b', f'{quantity}__{shift}', corrected)
>     print('Ausdruck:', expression)
>     print('Alt:     ', old)
>     print('Korrekt: ', corrected)
> path = 'smhtt_ul/validation_database/First_try_Run3_2024C/2024_mt_EMB.yaml'
> collect = False
> names = []
> with open(path) as handle:
>     for line in handle:
>         if line.rstrip() == '    EMBtauESshift_0p1:':
>             collect = True
>             continue
>         if collect:
>             if not line.startswith('    - '):
>                 break
>             names.append(line.strip()[2:])
> print('Im ES-Metadatenblock vorhanden:', [name for name in names if name.startswith(('q_', 'id_tau_vsJet_'))])
> PY`
>
> </details>
</details>

**Weil `exp` den gesamten Schnitt enthält, während `quant` jeweils eine einzelne Variable bezeichnet.** Der Code soll die Variablennamen durch ihre ES-Branches ersetzen und dabei die Auswahlbedingungen erhalten.

Zum Beispiel enthält eure Anti-Isolationsauswahl:

```text
(id_tau_vsJet_Tight_2<0.5 && id_tau_vsJet_VLoose_2>0.5)
```

Sie verlangt: **Tight nicht bestanden, VLoose bestanden.**

Mit dem bisherigen Suchmuster

```python
rf"\b({exp})\b"
```

wird der gesamte Ausdruck als regulärer Ausdruck interpretiert. Ich habe das ausprobiert: Dadurch kann der Schnitt beispielsweise auf Folgendes schrumpfen:

```text
(id_tau_vsJet_VLoose_2__EMBtauESshift_0p1)
```

**Die Vergleiche und das `&&` gehen verloren.** Damit würden falsche Ereignisse in der Kontrollregion landen.

Mit

```python
rf"\b({quant})\b"
```

sucht der Code dagegen jeden einzelnen Variablennamen. Das korrekte Ergebnis lautet:

```text
(id_tau_vsJet_Tight_2__EMBtauESshift_0p1<0.5
 && id_tau_vsJet_VLoose_2__EMBtauESshift_0p1>0.5)
```

Die Auswahl bleibt dieselbe, verwendet aber die zur ES-Verschiebung gehörenden Branches. `\b` begrenzt die Suche auf vollständige Variablennamen.

> was ist das für Syntax ? Ich checke das nicht mal

Das ist **Python mit einem Suchmuster**, einem sogenannten *regulären Ausdruck* oder *Regex*. Zerlegen wir diese Zeile:

```python
rf"\b({quant})\b"
```

Angenommen, die Variable enthält:

```python
quant = "pt_2"
```

Dann bedeuten die einzelnen Teile:

- **`"..."`**: Darin steht ein Text.
- **`f`**: Python setzt den Inhalt von `{quant}` ein, hier also `pt_2`.
- **`r`**: Python reicht die Backslashes unverändert an die Regex-Suche weiter.
- **`\b`**: Markiert eine Wortgrenze. So wird `pt_2` gefunden, ohne beispielsweise `pt_20` zu treffen.
- **`(...)`**: Gruppiert den gesuchten Namen.

Das fertige Suchmuster lautet damit:

```text
\b(pt_2)\b
```

Es bedeutet: **„Suche den vollständigen Variablennamen `pt_2`.“**

Im gesamten Aufruf wird daraus:

```python
exp = re.sub(
    rf"\b({quant})\b",           # Was suchen? Den Variablennamen.
    f"{quant}__{shiftname}",     # Wodurch ersetzen? Den ES-Branchnamen.
    exp,                        # Wo suchen? Im gesamten Schnitt.
)
```

`re.sub()` führt diese Textersetzung aus. Beispielsweise wird dadurch:

```text
pt_2 > 20
```

zu:

```text
pt_2__EMBtauESshift_0p1 > 20
```

**`exp` ist der ganze Schnitt. `quant` ist der einzelne Variablenname darin.** Deshalb gehört `{quant}` in das Suchmuster.

> aber wieso sollte das falsch sein

**Weil als Ersatz nur ein Variablenname eingesetzt wird. Wenn du den ganzen Schnitt ersetzt, geht die Bedingung verloren.**

Nehmen wir:

```python
exp = "pt_2 > 20"
quant = "pt_2"
```

Mit **`{exp}`** sucht der Code den vollständigen Text `pt_2 > 20` und ersetzt ihn durch den verschobenen Variablennamen:

```text
Vorher:  pt_2 > 20
Nachher: pt_2__EMBtauESshift_0p1
```

**Das `> 20` fehlt!** Der Schnitt verlangt dann keine Mindestenergie mehr. Eine alleinstehende Zahl wird als wahr ausgewertet, sobald sie ungleich null ist.

Mit **`{quant}`** wird ausschließlich `pt_2` ersetzt:

```text
Vorher:  pt_2 > 20
Nachher: pt_2__EMBtauESshift_0p1 > 20
```

Damit bleibt die Anforderung erhalten: **Der verschobene Tau-Querimpuls muss über 20 GeV liegen.**

> Kann doch nicht sein, dass das Jahre falsch war

<details><summary>4 previous messages</summary>

> Dein Einwand ist berechtigt. Das Beispiel zeigt einen Fehler in dieser Funktion; es sagt noch nichts darüber aus, seit wann sie so existiert oder welche früheren Läufe sie verwendet haben. Ich prüfe die Git-Historie und die Aufrufbedingungen.
>
> <details><summary>Explored 3 files, ran 2 commands</summary>
>
> <details><summary>Explored 4 files</summary>
>
> - Read `./smhtt_ul/shapes/produce_shapes_tauid_es.py`
> - Read `./smhtt_ul/shapes/produce_shapes_tauid_es.py`
> - Read `./smhtt_ul/shapes/utils.py`
> - Read `./smhtt_ul/tau_id_es_measurement/emb_tau_id_sfs_ul.sh`
>
> </details>
>
> - Ran `git -c safe.directory=/home/sebastian/mnt/work/Embedding/SMHTT_UL/smhtt_ul log -10 --format='%h %ad %s' --date=short -- shapes/utils.py`
>
> - Ran `git -c safe.directory=/home/sebastian/mnt/work/Embedding/SMHTT_UL/smhtt_ul blame -L 257,277 -- shapes/utils.py`
>
> </details>
>
> <details><summary>Explored a file, a search, ran 2 commands</summary>
>
> <details><summary>Explored a file, a search</summary>
>
> - Searched for `^def get_quantities_from_expression` in `variations.py`
> - Read `./smhtt_ul/ntuple_processor/variations.py`
>
> </details>
>
> - Ran `python3 - <<'PY'
> import ast
> import logging
> import re
> from pathlib import Path
> utils = ast.parse(Path('smhtt_ul/shapes/utils.py').read_text())
> outer = next(node for node in utils.body if isinstance(node, ast.FunctionDef) and node.name == 'book_tauES_histograms')
> replacement = next(node for node in outer.body if isinstance(node, ast.FunctionDef) and node.name == 'replace_expression')
> variations = ast.parse(Path('smhtt_ul/ntuple_processor/variations.py').read_text())
> quantities_fn = next(node for node in variations.body if isinstance(node, ast.FunctionDef) and node.name == 'get_quantities_from_expression')
> namespace = {'re': re, 'logger': logging.getLogger('read_only_check'), 'shiftname': 'EMBtauESshift_0p1'}
> exec(compile(ast.Module(body=[quantities_fn, replacement], type_ignores=[]), '<extracted_functions>', 'exec'), namespace)
> cut = '(id_tau_vsJet_Tight_2<0.5 && id_tau_vsJet_VLoose_2>0.5)'
> quants = {'EMBtauESshift_0p1': ['id_tau_vsJet_Tight_2', 'id_tau_vsJet_VLoose_2']}
> print('Originalfunktion, ohne Dateiänderung:')
> print('Eingabe:', cut)
> print('Ausgabe:', namespace['replace_expression'](cut, quants))
> PY`
>
> - Ran `git -c safe.directory=/home/sebastian/mnt/work/Embedding/SMHTT_UL/smhtt_ul show 6d793da7 -- shapes/utils.py`
>
> </details>
>
> <details><summary>Explored 2 files, a search</summary>
>
> - Searched for `anti_iso|same_sign|es_shifts|es_range|emb\{es` in `do_estimations.py`
> - Read `./smhtt_ul/shapes/do_estimations.py`
> - Read `./smhtt_ul/shapes/do_estimations.py`
>
> </details>
</details>

**Die konkrete Fehlerstelle ist bestätigt. Meine Erklärung war aber zu pauschal hinsichtlich möglicher Folgen für frühere Ergebnisse.**

Ich habe jetzt die Git-Historie geprüft:

- Commit **`6d793da7` aus 2024** hat die frühere Ersetzung `exp.replace(quant, …)` durch den Regex mit `{exp}` ersetzt.
- In derselben Änderung verwendet die benachbarte Funktion korrekt `{quant}`. Das spricht für einen Schreibfehler bei dieser Anpassung.
- Die fehlerhafte Zeile ist auch in `run3_2024` enthalten.

**Das bedeutet trotzdem nicht, dass alle bisherigen TauID-SFs falsch waren.** Hier betrifft die Funktion zusätzliche SS-/AntiIso-Histogramme des ES-verschobenen Embeddings. Das Binning und die OS-Histogramme des ES-Scans verwenden andere Codepfade.

Den konkreten AntiIso-Ausdruck habe ich mit der Originalfunktion isoliert getestet: Dabei verschwinden tatsächlich die Vergleiche. Dieser lokale Fehler ist also reproduzierbar.

Ob er ein früheres **Endergebnis** beeinflusst hat, hängt davon ab, welcher Code ausgeführt wurde und welche Kontrollhistogramme anschließend verwendet wurden. Dafür müssten wir eine konkrete frühere Produktion untersuchen. Die bisherige Prüfung belegt die Fehlerstelle, aber keine pauschale Ungültigkeit alter Messungen.

> wofür wird die Funktion überhaupt verwendet und was macht sie ?

<details><summary>2 previous messages</summary>

> Ich verfolge den Aufruf von `book_tauES_histograms()`, damit klar wird, welche Histogramme sie vorbereitet und wofür diese später verwendet werden.
>
> <details><summary>Explored 10 files, 2 searches, a list</summary>
>
> - Read `./smhtt_ul/shapes/utils.py`
> - Read `./smhtt_ul/shapes/produce_shapes_tauid_es.py`
> - Read `./smhtt_ul/shapes/produce_shapes_tauid_es.py`
> - Searched for `def book\(` in `booking.py`
> - Read `./smhtt_ul/shapes/do_estimations.py`
> - Read `./smhtt_ul/shapes/do_estimations.py`
> - Listed files in `smhtt_ul`
> - Searched for `/(qcd|ttbar_emb|convert_to_synced_shapes)\.py$`
> - Read `./smhtt_ul/tau_id_es_measurement/emb_tau_id_sfs_ul.sh`
> - Read `./smhtt_ul/shapes/estimations/qcd.py`
> - Read `./smhtt_ul/shapes/estimations/ttbar_emb.py`
> - Read `./smhtt_ul/shapes/convert_to_synced_shapes.py`
> - Read `./smhtt_ul/shapes/produce_shapes_tauid_es.py`
>
> </details>
</details>

**`book_tauES_histograms()` meldet die Histogramme für die verschiedenen Tau-Energieverschiebungen zur Berechnung an.** Die kleine Funktion `replace_expression()` darin passt dazu die Schnitt- und Gewichtsausdrücke an.

Der Ablauf in [utils.py](./smhtt_ul/shapes/utils.py:257) ist:

1. **Eine Energieverschiebung auswählen**, beispielsweise `+0,2 %`, mit dem Prozessnamen `emb0p2`.

2. **Die vorbereiteten Analyse-Einheiten holen.** Diese enthalten bereits die Kategorien, Schnitte und Histogrammvariablen für diesen ES-Punkt. Sie wurden vorher durch `add_tauES_datasets()` aufgebaut.

3. **Zusätzliche Kontrollregionen vorbereiten:**
   - **SS:** gleiche Ladung statt entgegengesetzter Ladung.
   - **AntiIso:** Tight-TauID nicht bestanden, VLoose bestanden.

4. **Die neuen Kontrollregionsausdrücke an die Energieverschiebung anpassen.** Hier arbeitet `replace_expression()`: Es soll einzelne Variablennamen durch ihre ES-Branches ersetzen. Genau hier sitzt der besprochene Regexfehler.

5. **Alles beim `UnitManager` anmelden.** Erst später liest der `RunManager` die Ereignisse und füllt die Histogramme.

Physikalisch erlauben solche Kontrollregionen, Hintergründe zu untersuchen. Beispielsweise kann man in einer SS-Region aus Daten die QCD-Komponente abschätzen, nachdem andere Beiträge abgezogen wurden.

**Für deinen aktuellen Ablauf ist die tatsächliche Verwendung entscheidend:** Die normalen OS-Histogramme der ES-Punkte werden weiterverwendet. Die zusätzlichen **ES-spezifischen SS- und AntiIso-Histogramme** werden bei deinem jetzigen `--do-qcd --do-emb-tt`-Aufruf jedoch nicht ausgewertet: Die QCD-Schätzung verwendet dafür das nominale Embedding.

Der Regexfehler betrifft somit diese zusätzlichen Kontrollregionsausdrücke; die bereits vorbereiteten normalen OS-Auswahlen verändert er nicht.

> checke nicht was die Funktion macht

**Sie gibt dem Programm einen Arbeitsauftrag: „Berechne diese Histogramme.“**

Nehmen wir **einen einzigen ES-Punkt: Tauenergie +0,2 %**. Dafür sollen beispielsweise diese drei `m_vis`-Histogramme entstehen:

| Histogramm | Welche Ereignisse werden ausgewählt? |
|---|---|
| OS | Myon und Tau haben entgegengesetzte Ladungen. |
| SS | Myon und Tau haben gleiche Ladungen. |
| AntiIso | Der Tau besteht VLoose, aber nicht Tight. |

`book_tauES_histograms()` holt die bereits vorbereitete Analyse für **+0,2 %**, ergänzt die SS-/AntiIso-Auswahlen und meldet diese Histogramme zur Berechnung an. Das wiederholt sie für jeden ES-Punkt und jede Kategorie.

**Die Ereignisse werden erst später eingelesen und in die Histogramme gezählt.**

Die kleine Funktion **`replace_expression()` innerhalb dieser Funktion** erledigt dabei nur eine Textersetzung. Beispielsweise:

```text
pt_2 > 20
```

wird zu:

```text
pt_2__EMBtauESshift_0p2 > 20
```

Damit verwendet auch eine neu hinzugefügte Kontrollregionsauswahl die Größen für **denselben ES-Punkt +0,2 %**. Genau diese Textersetzung war die Stelle mit `{exp}` beziehungsweise `{quant}`.

> Muon und Tau gleiche ladung ist doch falsch

**Für dein gesuchtes \(Z\to\tau^+\tau^-\)-Signal hast du recht:** Das Myon und der hadronisch zerfallende Tau haben entgegengesetzte Ladungen. Das ist die **OS-Signalregion**.

Die **SS-Auswahl** verlangt absichtlich gleiche Ladungen. Sie definiert eine **Kontrollregion zur Untersuchung von Hintergründen**.

Dabei hätte ich präziser **„Tau-Kandidat“** sagen müssen: Ein rekonstruiertes Objekt kann die Tau-Auswahl bestehen, obwohl es beispielsweise ein Jet ist. Solche falsch identifizierten Kandidaten müssen zum Myon keine entgegengesetzte Ladung haben.

Also:

- **OS:** Hier untersuchen wir unser Signal.
- **SS:** Hier untersuchen wir Hintergründe, um ihren Beitrag in der Signalregion abzuschätzen.

Das SS-Histogramm ist deshalb eine zusätzliche Kontrollverteilung.

> Okay und warum haben wir da jetzt einen Regexfehler, wenn er eh  nur Text ersetzt

**Weil dieser Text später als Auswahlbedingung ausgeführt wird.** Eine falsche Textersetzung verändert dadurch, welche Ereignisse ins Histogramm kommen.

`re.sub()` arbeitet nach diesem Prinzip:

```python
re.sub(Suchmuster, Ersatztext, ursprünglicherText)
```

Unser Ersatztext enthält **nur den verschobenen Variablennamen**. Deshalb muss das Suchmuster auch nur den Variablennamen finden:

```text
Richtig:
„pt_2“ ersetzen
pt_2 > 20  →  pt_2__shift > 20
```

Sucht es dagegen den ganzen Schnitt, kann Folgendes passieren:

```text
Falsch:
„pt_2 > 20“ ersetzen
pt_2 > 20  →  pt_2__shift
```

Die Textfunktion weiß nicht, dass `> 20` erhalten bleiben muss. Sie ersetzt genau das, was das Suchmuster findet.

**Präziser ist deshalb: ein logischer Fehler im Regex-Suchmuster.** Die Syntax kann gültig sein und der Code ohne Fehlermeldung laufen – während die resultierende Auswahl falsch ist.

> Ich verstehe nicht ganz zu welchen Problemen das führen kann

**Ereignisse können im falschen Histogramm landen.** Dadurch stimmen dessen Ereigniszahl und möglicherweise seine Form nicht mehr.

Ein konkretes Beispiel: Die AntiIso-Region soll Kandidaten enthalten, die **VLoose bestehen, aber Tight nicht bestehen**.

Nehmen wir einen Kandidaten, der **beide** besteht:

| Prüfung | Richtiger Schnitt | Möglicher fehlerhafter Schnitt |
|---|---|---|
| Bedingung | VLoose bestanden **und Tight nicht bestanden** | Nur VLoose bestanden |
| Kandidat wird aufgenommen? | **Nein** | **Ja** |

Durch den Fehler gelangt dieser Kandidat also in die AntiIso-Verteilung, obwohl er dort ausgeschlossen werden sollte.

Das kann folgende Folgen haben:

- **Falsche Ereigniszahl:** Das Histogramm enthält zusätzliche oder fehlende Ereignisse.
- **Falsche Verteilungsform:** Die zusätzlich aufgenommenen Kandidaten können eine andere `m_vis`-Verteilung haben.
- **Verzerrte Hintergrundschätzung:** Wenn dieses Histogramm dafür verwendet wird, kann auch die daraus berechnete Hintergrundvorhersage falsch werden.

**Für deinen zuletzt geprüften Ablauf ist die Reichweite begrenzt:** Die betroffenen ES-AntiIso-Histogramme werden dort zwar erzeugt, anschließend aber nicht ausgewertet. Die normalen OS-Histogramme des ES-Scans laufen über einen anderen Pfad. Deshalb belegt dieser Fehler allein keine falschen SF-Ergebnisse.

> aber wieso macht der Code das nicht ?

**Die Tight-Bedingung steht zunächst korrekt im Code. Sie wird aber durch die fehlerhafte Textersetzung entfernt.**

Der Ablauf ist:

1. Ursprünglich steht in `exp`:
   ```text
   Tight nicht bestanden UND VLoose bestanden
   ```

2. Diese Zeile überschreibt `exp`:
   ```python
   exp = re.sub(...)
   ```

3. Mit dem falschen Suchmuster kann danach nur noch Folgendes darin stehen:
   ```text
   verschobene VLoose-Variable
   ```

4. Beim späteren Auswählen der Ereignisse bekommt ROOT **nur diesen veränderten Ausdruck**. Die ursprüngliche Tight-Bedingung ist darin verschwunden und wird deshalb nicht mehr geprüft.

Der entscheidende Punkt ist also: **Der Schnitt war ursprünglich richtig, wird aber beim Vorbereiten der ES-Variation beschädigt.** Deshalb soll die Ersetzung nur den Variablennamen `{quant}` treffen.

> zeige mir das an konkreten Beispiel und Name und Code

<details><summary>2 previous messages</summary>

> Ich nehme den echten AntiIso-Schnitt aus deinem Code und führe die Ersetzungsfunktion isoliert aus. So siehst du die tatsächlichen Variablennamen und den Ausdruck vor und nach der Ersetzung.
>
> <details><summary>Explored 3 files, ran a command</summary>
>
> <details><summary>Explored 3 files</summary>
>
> - Read `./smhtt_ul/shapes/utils.py`
> - Read `./smhtt_ul/config/shapes/variations.py`
> - Read `./smhtt_ul/shapes/produce_shapes_tauid_es.py`
>
> </details>
>
> - Ran `python3 - <<'PY'
> import ast
> import copy
> import logging
> from pathlib import Path
> import re
>
> source = ast.parse(Path('smhtt_ul/shapes/utils.py').read_text())
> outer = next(n for n in source.body if isinstance(n, ast.FunctionDef) and n.name == 'book_tauES_histograms')
> helper = next(n for n in outer.body if isinstance(n, ast.FunctionDef) and n.name == 'replace_expression')
> variations = ast.parse(Path('smhtt_ul/ntuple_processor/variations.py').read_text())
> extract = next(n for n in variations.body if isinstance(n, ast.FunctionDef) and n.name == 'get_quantities_from_expression')
> config = ast.parse(Path('smhtt_ul/config/shapes/variations.py').read_text())
> anti_iso = next(n for n in config.body if isinstance(n, ast.Assign) and any(isinstance(t, ast.Name) and t.id == 'anti_iso_lt_no_ff' for t in n.targets))
> cut = ast.literal_eval(anti_iso.value.args[2].args[0])
> metadata = []
> collect = False
> with open('smhtt_ul/validation_database/First_try_Run3_2024C/2024_mt_EMB.yaml') as h:
>     for line in h:
>         if line.rstrip() == '    EMBtauESshift_0p2:':
>             collect = True
>             continue
>         if collect:
>             if not line.startswith('    - '):
>                 break
>             metadata.append(line.strip()[2:])
> assert metadata
> shift = 'EMBtauESshift_0p2'
> namespace = {'re': re, 'logger': logging.getLogger('example'), 'shiftname': shift}
> exec(compile(ast.Module(body=[extract, helper], type_ignores=[]), '<existing_helpers>', 'exec'), namespace)
> old = namespace['replace_expression'](cut, {shift: metadata})
> fixed = copy.deepcopy(helper)
> count = 0
> for node in ast.walk(fixed):
>     if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and isinstance(node.func.value, ast.Name) and node.func.value.id == 're' and node.func.attr == 'sub':
>         for part in ast.walk(node.args[0]):
>             if isinstance(part, ast.FormattedValue) and isinstance(part.value, ast.Name) and part.value.id == 'exp':
>                 part.value.id = 'quant'
>                 count += 1
> assert count == 1
> exec(compile(ast.fix_missing_locations(ast.Module(body=[fixed], type_ignores=[])), '<corrected_only_in_memory>', 'exec'), namespace)
> new = namespace['replace_expression'](cut, {shift: metadata})
> print('Prozess: emb0p2 (+0,2 Prozent)')
> print('ES-Metadaten enthalten:', sorted(set(metadata) & namespace['get_quantities_from_expression'](cut)))
> print('Originaler Schnitt:', cut)
> print('Originalfunktion:', old)
> print('Mit quant statt exp:', new)
> values = {f'id_tau_vsJet_Tight_2__{shift}': 1, f'id_tau_vsJet_VLoose_2__{shift}': 1}
> def passes(expr):
>     for name, value in values.items():
>         expr = expr.replace(name, str(value))
>     return bool(eval(expr.replace('&&', ' and '), {'__builtins__': {}}, {}))
> print('Kandidat mit Tight=1 und VLoose=1:')
> print('Alter Schnitt akzeptiert:', passes(old))
> print('Korrigierter Schnitt akzeptiert:', passes(new))
> print('Keine Dateien geaendert.')
> PY`
>
> </details>
</details>

Nehmen wir die **echte Variation `anti_iso_lt_no_ff`** aus [variations.py](./smhtt_ul/config/shapes/variations.py:356).

**1. Der ursprüngliche Schnitt**

```python
exp = "(id_tau_vsJet_Tight_2<0.5 && id_tau_vsJet_VLoose_2>0.5)"
```

Das bedeutet: **Tight nicht bestanden UND VLoose bestanden.**

Für den ES-Prozess `emb0p2`, also **+0,2 %**, gilt:

```python
shiftname = "EMBtauESshift_0p2"
```

Die Schleife bearbeitet diese beiden Variablennamen nacheinander:

```python
"id_tau_vsJet_Tight_2"
"id_tau_vsJet_VLoose_2"
```

**2. Was dein bisheriger Code daraus macht**

In [utils.py](./smhtt_ul/shapes/utils.py:268) steht:

```python
exp = re.sub(
    rf"\b({exp})\b",
    f"{quant}__{shiftname}",
    exp,
)
```

Ich habe die Originalfunktion mit diesem Schnitt ausgeführt. Das Ergebnis war:

```text
(id_tau_vsJet_VLoose_2__EMBtauESshift_0p2)
```

**Die Tight-Bedingung und beide Vergleiche sind verschwunden.** Je nach Schleifenreihenfolge kann stattdessen nur die Tight-Variable übrig bleiben.

**3. Was mit `{quant}` herauskommt**

Mit:

```python
exp = re.sub(
    rf"\b({quant})\b",
    f"{quant}__{shiftname}",
    exp,
)
```

entsteht korrekt:

```text
(id_tau_vsJet_Tight_2__EMBtauESshift_0p2<0.5
 && id_tau_vsJet_VLoose_2__EMBtauESshift_0p2>0.5)
```

**4. Ein konkreter Kandidat zeigt die Folge**

Angenommen, seine verschobenen Werte sind:

```text
Tight  = 1   → bestanden
VLoose = 1   → bestanden
```

Dann ergibt sich:

```text
Richtiger Schnitt: (1 < 0.5 && 1 > 0.5) → falsch → ausgeschlossen
Alter Schnitt:    (1)                   → wahr   → aufgenommen
```

Dieser Kandidat gehört **nicht** in die AntiIso-Region, wird durch den beschädigten Schnitt aber aufgenommen. Genau das habe ich im isolierten Test bestätigt; Dateien wurden dabei nicht verändert.

> Dann verändere das im Code und schreibe einen langen Kommentar warum das verändert wird und dass das durch einen KI Scan gefunden wurde

<details><summary>6 previous messages</summary>

> Ich ändere das Suchmuster auf `{quant}` und ergänze einen ausführlichen Kommentar mit Ursache, Folgen und dem Hinweis auf den KI-Scan. Danach prüfe ich die Ersetzung mit dem echten AntiIso-Schnitt.
>
> <details><summary>Explored 3 files, a list</summary>
>
> - Read `./smhtt_ul/shapes/utils.py`
> - Read `./smhtt_ul/config/shapes/variations.py`
> - Read `./smhtt_ul/config/shapes/variations.py`
> - Listed files in `.`
>
> </details>
>
> erkläre mir außerdem noch physikalisch wo die Funktion angewandt wird
>
> Physikalisch greift die Funktion bei den SS- und AntiIso-Kontrollregionen des energieverschobenen Embeddings ein: Die neu eingesetzten Schnitte sollen dieselben ES-Branches verwenden wie das übrige Histogramm. Ich nehme diese Einordnung in den Kommentar auf und unterscheide dabei zwischen erzeugten und später tatsächlich verwendeten Histogrammen.
>
> <details><summary>Edited a file, explored 3 files, ran a command</summary>
>
> - Ran `for ancestor in / /home /home/sebastian /home/sebastian/mnt /home/sebastian/mnt/work /home/sebastian/mnt/work/Embedding /home/sebastian/mnt/work/Embedding/SMHTT_UL /home/sebastian/mnt/work/Embedding/SMHTT_UL/smhtt_ul /home/sebastian/mnt/work/Embedding/SMHTT_UL/smhtt_ul/shapes; do if [ -f "$ancestor/AGENTS.md" ]; then printf '%s\n' "$ancestor/AGENTS.md"; cat "$ancestor/AGENTS.md"; fi; done`
>
> <details><summary>Explored 3 files</summary>
>
> - Read `./smhtt_ul/shapes/produce_shapes_tauid_es.py`
> - Read `./smhtt_ul/tau_id_es_measurement/emb_tau_id_sfs_ul.sh`
> - Read `./smhtt_ul/shapes/estimations/qcd.py`
>
> </details>
>
> - Wrote `./smhtt_ul/shapes/utils.py` (+37 -7)
>
> </details>
>
> <details><summary>Ran 2 commands</summary>
>
> - Ran `python3 - <<'PY'
> import ast
> import logging
> from pathlib import Path
> import re
>
> path = Path('smhtt_ul/shapes/utils.py')
> source = path.read_text()
> compile(source, str(path), 'exec')
> tree = ast.parse(source)
> outer = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == 'book_tauES_histograms')
> helper = next(n for n in outer.body if isinstance(n, ast.FunctionDef) and n.name == 'replace_expression')
> var_tree = ast.parse(Path('smhtt_ul/ntuple_processor/variations.py').read_text())
> extract = next(n for n in var_tree.body if isinstance(n, ast.FunctionDef) and n.name == 'get_quantities_from_expression')
> config = ast.parse(Path('smhtt_ul/config/shapes/variations.py').read_text())
> anti_iso = next(n for n in config.body if isinstance(n, ast.Assign) and any(isinstance(t, ast.Name) and t.id == 'anti_iso_lt_no_ff' for t in n.targets))
> cut = ast.literal_eval(anti_iso.value.args[2].args[0])
> shift = 'EMBtauESshift_0p2'
> namespace = {'re': re, 'logger': logging.getLogger('read_only_check'), 'shiftname': shift}
> exec(compile(ast.Module(body=[extract, helper], type_ignores=[]), '<actual_helpers>', 'exec'), namespace)
> replace = namespace['replace_expression']
> metadata = []
> collect = False
> with open('smhtt_ul/validation_database/First_try_Run3_2024C/2024_mt_EMB.yaml') as handle:
>     for line in handle:
>         if line.rstrip() == f'    {shift}:':
>             collect = True
>             continue
>         if collect:
>             if not line.startswith('    - '):
>                 break
>             metadata.append(line.strip()[2:])
> assert metadata
> quants = {shift: metadata}
> tight = f'id_tau_vsJet_Tight_2__{shift}'
> vloose = f'id_tau_vsJet_VLoose_2__{shift}'
> rewritten = replace(cut, quants)
> assert rewritten == f'({tight}<0.5 && {vloose}>0.5)', rewritten
> for tight_value, vloose_value, expected in [(0, 1, True), (1, 1, False), (0, 0, False), (1, 0, False)]:
>     condition = rewritten.replace(tight, str(tight_value)).replace(vloose, str(vloose_value)).replace('&&', ' and ')
>     assert bool(eval(condition, {'__builtins__': {}}, {})) == expected
> assert replace('q_1*q_2>0', quants) == f'q_1__{shift}*q_2__{shift}>0'
> assert replace('1.0', quants) == '1.0'
> assert replace('pt_2 > 20 && pt_20 > 40 && my_pt_2 > 0 && pt_2__other > 0', {shift: ['pt_2']}) == f'pt_2__{shift} > 20 && pt_20 > 40 && my_pt_2 > 0 && pt_2__other > 0'
> assert replace(f'q_1__{shift}*q_2__{shift}>0', quants) == f'q_1__{shift}*q_2__{shift}>0'
> assert replace('unaffected > 0', quants) == 'unaffected > 0'
> print('PASS: Python-Syntax, echter AntiIso-Schnitt mit 4 Kandidaten, SS, Wortgrenzen, bereits verschobene Branches, konstante Gewichte und unbetroffene Variablen.')
> print('AntiIso nach Korrektur:', rewritten)
> PY`
> - Ran `git -c safe.directory=/home/sebastian/mnt/work/Embedding/SMHTT_UL/smhtt_ul diff --check -- shapes/utils.py
> nl -ba shapes/utils.py | sed -n '263,315p'`
>
> </details>
</details>

Die Änderung ist in [utils.py](./smhtt_ul/shapes/utils.py:267) umgesetzt: Das Suchmuster verwendet jetzt `{quant}`. Der ausführliche Kommentar erklärt den Fehler, seine Folgen und dass er **durch einen KI-Scan gefunden und anschließend mit einem isolierten Python-Test bestätigt wurde**.

Physikalisch gehört die Funktion zur Histogrammproduktion deiner **μτ-Analyse mit verschiedenen Tau-Energieskalen**.

Du untersuchst das Signal \(Z\to\tau^+\tau^-\), wobei ein Tau zum Myon und das andere hadronisch zerfällt. Gleichzeitig können beispielsweise Jets als Tau-Kandidaten erkannt werden. Um solche Hintergründe zu untersuchen, erzeugt das Programm zusätzliche Kontrollverteilungen:

- **SS:** Myon und Tau-Kandidat haben gleiche Ladungen. Diese Region dient insbesondere zur Untersuchung des QCD-Hintergrunds.
- **AntiIso:** Der Tau-Kandidat besteht VLoose, aber nicht Tight. Diese Region hilft, falsch identifizierte Tau-Kandidaten zu untersuchen.

**Genau bei den zusätzlichen Kontrollregionen für ES-verschobenes Embedding greift die korrigierte Textersetzung ein.** Für beispielsweise **+0,2 % Tauenergie** müssen auch deren neu eingesetzte Schnitte die Branches dieses ES-Punkts verwenden. Dabei muss „Tight nicht bestanden UND VLoose bestanden“ vollständig erhalten bleiben.

In deinem zuletzt geprüften CONTROL-Ablauf werden diese zusätzlichen ES-Kontrollhistogramme erzeugt, anschließend aber nicht für eine ES-abhängige Hintergrundschätzung verwendet. Die QCD-Schätzung verwendet dafür das nominale Embedding.

Die Python-Syntax und isolierte Prüfungen für AntiIso, SS, Wortgrenzen und bereits verschobene Branches bestehen. Ein vollständiger ROOT-Lauf wurde nicht gestartet.

> also verwendet mein code die stelle gar nicht

**Doch, dein Code führt diese Stelle aus.**

Beim CONTROL-Aufruf mit `--special-analysis TauID_ES` passiert:

```text
book_tauES_histograms()
    → replace_expression()
    → zusätzliche ES-SS-/AntiIso-Histogramme werden vorbereitet
```

**Diese zusätzlichen Histogramme werden erzeugt.** Die anschließende Hintergrundschätzung verwendet in deinem aktuellen Ablauf jedoch das **nominale Embedding**, statt die ES-spezifischen Kontrollhistogramme auszuwerten.

Meine Aussage „nicht verwendet“ bezog sich auf **die spätere Auswertung dieser zusätzlichen Histogramme**. Die korrigierte Codezeile selbst wird ausgeführt und beeinflusst deren Auswahl.

> wieso das : Die anschließende Hintergrundschätzung verwendet in deinem aktuellen Ablauf jedoch das **nominale Embedding**, statt die ES-spezifischen Kontrollhistogramme auszuwerten.

<details><summary>2 previous messages</summary>

> Ich schaue in den QCD-Schätzer, an welcher Stelle er das nominale Embedding auswählt und ob er überhaupt einen ES-Prozessnamen übergeben bekommt.
>
> <details><summary>Explored 7 files, 2 searches</summary>
>
> - Read `./smhtt_ul/shapes/estimations/qcd.py`
> - Read `./smhtt_ul/shapes/do_estimations.py`
> - Read `./smhtt_ul/tau_id_es_measurement/emb_tau_id_sfs_ul.sh`
> - Read `./smhtt_ul/shapes/estimations/ttbar_emb.py`
> - Read `./smhtt_ul/shapes/do_estimations.py`
> - Searched for `"EMB"|"emb"|_dataset_map|_process_map` in `__init__.py`
> - Searched for `"EMB"` in `defaults.py`
> - Read `./smhtt_ul/shapes/estimations/qcd.py`
> - Read `./smhtt_ul/shapes/do_estimations.py`
>
> </details>
</details>

**Weil der QCD-Schätzer ausdrücklich `"EMB"` als abzuziehenden Beitrag vorgibt.** Die ES-Prozesse wie `emb0p2` werden dort nicht ausgewählt.

In [qcd.py](./smhtt_ul/shapes/estimations/qcd.py:78) steht:

```python
procs_to_subtract = [
    "EMB", "ZL", "ZJ", "TTL", "TTJ",
    "VVL", "VVJ", "STL", "STJ", "W"
]
```

Für die SS-Region berechnet er damit:

```text
QCD = SS-Daten − nominales Embedding − übrige Hintergründe
```

Anschließend überträgt er das Ergebnis mit dem SS→OS-Faktor in die Signalregion.

Obwohl zusätzlich ein Histogramm für **`emb0p2`** vorhanden ist, greift dieser Code weiterhin auf **`EMB`** zurück. Er wiederholt die Subtraktion nicht für jeden ES-Punkt.

**Physikalisch bedeutet das: Beim Tauenergie-Scan bleibt die QCD-Vorhersage unverändert.** Eine mögliche ES-Abhängigkeit des Embedding-Anteils in der SS-Region wird dabei vernachlässigt.

Warum die ursprünglichen Entwickler diese Vorgehensweise gewählt haben, ist im geprüften Code nicht dokumentiert. Ob diese Näherung ausreichend ist, hängt davon ab, wie groß der Embedding-Beitrag in SS ist und wie stark er sich mit der Tauenergie verändert.

> Okay erkläre mir warum wir das brauchen : **Die tatsächlichen 2024-Systematiknamen buchen**
>
> Die bisherigen Namen wie `PileUpUp`, `jesUncTotalUp` oder `tauEsDM0Up` fehlen in deinen 2024-Ntuples. Dort heißen sie beispielsweise `CMS_pileup_2024Up` und `CMS_scale_j_TotalUp`.
>
> Füge in [produce_shapes_tauid_es.py (line 715)](./smhtt_ul/shapes/produce_shapes_tauid_es.py:715) **direkt unter**
> ```
>         if not args.skip_systematic_variations:
> ```
>
> diesen Block ein:
> ```arduino
>             if args.era == "2024":
>                 for process in sorted(simulatedProcsDS[channel] | embS):
>                     units = nominals[args.era]["units"][channel][process]
>                     native_shifts = units[0].dataset.quantities_per_vars
>
>                     _book_histogram(
>                         processes={process},
>                         variations=[
>                             ReplaceVariable(name, name)
>                             for name in sorted(native_shifts)
>                             if not name.startswith("EMBtauESshift_")
>                         ],
>                     )
>
>                 _book_histogram(
>                     processes={"ttt", "ttl", "ttj"} & procS,
>                     variations=[variations.top_pt],
>                 )
>                 _book_histogram(
>                     processes=jetFakesDS[channel],
>                     variations=[variations.jet_to_tau_fake],
>                 )
>                 continue
> ```
>
> Die vorhandenen Buchungen stehen danach weiterhin darunter. Das `continue` überspringt sie für 2024, damit die nicht vorhandenen Run-2-Namen nicht zusätzlich angefordert werden.
>
> Die ES-Punkte werden separat als Prozesse wie `embminus0p1` erzeugt. Deshalb werden sie hier ausgeschlossen. Die zusätzlichen Top-\\(p_T\\)- und Jet→Tau-Fake-Variationen werden durch Gewichtsformeln erzeugt und separat gebucht.

<details><summary>2 previous messages</summary>

> Ich prüfe die vorhandenen Buchungen und `ReplaceVariable`, damit ich dir zeigen kann, warum die Namen aus den Ntuples exakt passen müssen und was der vorgeschlagene Block ändert.
>
> <details><summary>Explored 3 files, 2 searches, ran 2 commands</summary>
>
> <details><summary>Explored 2 files, a search</summary>
>
> - Read `./smhtt_ul/shapes/produce_shapes_tauid_es.py`
> - Read `./smhtt_ul/ntuple_processor/variations.py`
> - Searched for `PileUpUp|jesUncTotalUp|tauEsDM0Up|top_pt =|jet_to_tau_fake =` in `variations.py`
>
> </details>
>
> - Ran `python3 - <<'PY'
> from pathlib import Path
> wanted = {'PileUpUp', 'jesUncTotalUp', 'tauEsDM0Up', 'CMS_pileup_2024Up', 'CMS_scale_j_TotalUp'}
> for sample in ['DY', 'EMB']:
>     path = Path(f'smhtt_ul/validation_database/First_try_Run3_2024C/2024_mt_{sample}.yaml')
>     keys = []
>     block = False
>     for line in path.open():
>         if line.rstrip() == 'quantities_per_vars:':
>             block = True
>             continue
>         if block:
>             if line and not line[0].isspace():
>                 break
>             if line.startswith('    ') and not line.startswith('     ') and line.rstrip().endswith(':'):
>                 keys.append(line.strip()[:-1])
>     print(sample, 'Anzahl Variationen:', len(keys))
>     print('Genannte Namen:', {name: name in keys for name in sorted(wanted)})
>     print('Weitere Beispiele:', [name for name in keys if not name.startswith('EMBtauESshift_')][:10])
> PY
> nl -ba smhtt_ul/shapes/utils.py | sed -n '18,105p'`
>
> <details><summary>Explored 4 files, a search</summary>
>
> - Read `./smhtt_ul/config/shapes/variations.py`
> - Read `./smhtt_ul/config/shapes/variations.py`
> - Read `./smhtt_ul/config/shapes/variations.py`
> - Searched for `puweight|pu_weight|pileup` in `process_selection.py`
> - Read `./smhtt_ul/shapes/produce_shapes_tauid_es.py`
>
> </details>
>
> - Ran `python3 - <<'PY'
> from pathlib import Path
> wanted = {'CMS_pileup_2024Up', 'CMS_scale_j_TotalUp', 'CMS_eff_m_id_stat_2024Up'}
> for sample in ['DY', 'EMB']:
>     print(sample)
>     in_block = False
>     current = None
>     for line in Path(f'smhtt_ul/validation_database/First_try_Run3_2024C/2024_mt_{sample}.yaml').open():
>         if line.rstrip() == 'quantities_per_vars:':
>             in_block = True
>             continue
>         if not in_block:
>             continue
>         if line and not line[0].isspace():
>             break
>         if line.startswith('    ') and not line.startswith('     ') and line.rstrip().endswith(':'):
>             current = line.strip()[:-1]
>             if current in wanted:
>                 print(current + ':')
>         elif current in wanted and line.startswith('    - '):
>             print(' ', line.strip()[2:])
> PY`
>
> </details>
</details>

**Du möchtest Histogramme mit allen Systematikvariationen erzeugen. Dafür muss der Code genau die Variationsnamen anfordern, die deine 2024-Ntuples enthalten.** Der vorgeschlagene Block stellt diese Verbindung her.

Ein konkretes Beispiel ist das Pileup-Gewicht. Bisher steht in der Konfiguration:

```python
ReplaceVariable("CMS_PileUpUp", "PileUpUp")
```

Die beiden Argumente bedeuten:

```python
ReplaceVariable(
    "Name der Variation im Ausgabehistogramm",
    "Name der vorhandenen Variation im Ntuple",
)
```

Damit sucht der alte Code nach einer Variation namens `PileUpUp`. Deine 2024-Ntuples enthalten aber **`CMS_pileup_2024Up`**. Für das Gewicht ergibt sich:

```text
Nominal:           puweight
Alte Anforderung:  puweight__PileUpUp
Vorhanden 2024:    puweight__CMS_pileup_2024Up
```

**Bei einem fehlenden Namen bricht `ReplaceVariable` mit `NameError` ab.** Das ist in [variations.py](./smhtt_ul/ntuple_processor/variations.py:74) ausdrücklich implementiert.

Der vorgeschlagene Block arbeitet deshalb so:

1. **Vorhandene Namen auslesen.**
   ```python
   native_shifts = units[0].dataset.quantities_per_vars
   ```
   Diese Metadaten enthalten die Variationsnamen und die jeweils betroffenen Größen.

2. **Für jede vorhandene Variation Histogramme anmelden.**
   ```python
   ReplaceVariable(name, name)
   ```
   Beispielsweise:
   ```python
   ReplaceVariable("CMS_pileup_2024Up", "CMS_pileup_2024Up")
   ```
   Der Code ersetzt dabei betroffene Gewichte, Schnittvariablen und Histogrammvariablen durch ihre entsprechenden Branches.

3. **Embedding und MC getrennt behandeln.** Jedes Dataset liefert seine eigene Liste. So werden beispielsweise keine MC-Pileup-Variationen vom Embedding verlangt.

4. **Die ES-Scanpunkte auslassen.** `EMBtauESshift_*` wird bereits separat über Prozesse wie `emb0p2` behandelt. Hier geht es um zusätzliche Systematik-Histogramme.

5. **Die alten Buchungen überspringen.** Das `continue` verhindert, dass anschließend trotzdem die fehlenden Run-2-Namen angefordert werden. Die spätere Histogrammberechnung läuft weiter.

Top-\(p_T\)- und Jet→Tau-Fake-Variationen werden zusätzlich gebucht, weil ihre Änderungen durch Python-Gewichtsformeln entstehen.

**Physikalisch liefern die Up/Down-Histogramme die Änderung deiner Vorhersage durch unsichere Gewichte oder Kalibrierungen.** Der Fit kann daraus deren Einfluss auf die SF-Messung berücksichtigen. Welche Unsicherheiten und Korrelationen tatsächlich ins Fitmodell gehören, muss anschließend passend festgelegt werden; das erledigt dieser Buchungsblock allein noch nicht.

> Die Frage ist, ob dann das gleiche wie vorher passiert und warum wir nicht einfach auf Run3 Namen umstellen ? steht dazu was im anderen branch ? run3 ?

<details><summary>2 previous messages</summary>

> Ich vergleiche die Systematik-Buchungen mit `run3_2024`. Dabei prüfe ich auch, ob einfaches Umbenennen denselben Umfang ergibt wie der vorgeschlagene Block, der alle vorhandenen Variationen ausliest.
>
> <details><summary>Explored 2 files, 3 searches, ran 5 commands</summary>
>
> <details><summary>Explored 2 files</summary>
>
> - Read `./smhtt_ul/shapes/produce_shapes_tauid_es.py`
> - Read `./smhtt_ul/config/shapes/variations.py`
>
> </details>
>
> - Ran `git -c safe.directory=/home/sebastian/mnt/work/Embedding/SMHTT_UL/smhtt_ul diff --stat tauID_SFs_dev_run3_CW_SK run3_2024 -- config/shapes/variations.py shapes/produce_shapes_tauid_es.py shapes/produce_shapes.py config/shapes/process_selection.py
> rg --files smhtt_ul/config/shapes | rg -i 'variation|run3|2024'`
>
> - Ran `git -c safe.directory=/home/sebastian/mnt/work/Embedding/SMHTT_UL/smhtt_ul for-each-ref --format='%(refname:short) %(objectname:short)' refs/heads refs/remotes/origin`
>
> <details><summary>Explored 3 searches</summary>
>
> - Searched for `CMS_PileUp|CMS_pileup|CMS_scale_j_Total|CMS_scale_t_dm0|CMS_scale_t_DM0|CMS_eff_m_trigger|CMS_eff_t` in `tau_id_es_measurement`
> - Searched for `^class Variation` in `_booking.py`
> - Searched for `replace.*Era|Era.*replace|variation.name` in `ntuple_processor`
>
> </details>
>
> - Ran `rg -n -m 16 'UP|DOWN|replace.*Up|endswith.*Up|CMS_PileUp|CMS_eff_m_' smhtt_ul/shapes/convert_to_synced_shapes.py smhtt_ul/tau_id_es_measurement/*.py
> sed -n '656,692p' smhtt_ul/config/shapes/variations.py
> rg --files smhtt_ul/config/shapes | rg -i 'variation|run3|2024'`
>
> - Ran `git -c safe.directory=/home/sebastian/mnt/work/Embedding/SMHTT_UL/smhtt_ul show run3_2024:config/shapes/variations.py | rg -n -A 8 -B 2 '^pileup_reweighting|^jet_es =|^tau_es_1prong =|CMS_pileup_2024|CMS_scale_j_Total|^btagging_2024'`
>
> - Ran `git -c safe.directory=/home/sebastian/mnt/work/Embedding/SMHTT_UL/smhtt_ul show run3_2024:shapes/produce_shapes.py | rg -n -A 15 -B 10 'args.era == "2024"|btagging_2024|variations.pileup_reweighting|variations.jet_es'`
>
> </details>
</details>

**Ja, wir können die bestehenden Definitionen gezielt auf die Run-3-Namen umstellen.** Mein vorgeschlagener automatischer Block ist **kein exakt gleicher Ersatz** für die bisherige Systematikauswahl.

Die Histogrammberechnung verwendet bei beiden Wegen `ReplaceVariable`. Der Unterschied ist die Auswahl:

- **Bisher:** bestimmte Systematikgruppen für bestimmte Prozesse.
- **Automatischer Block:** alle im jeweiligen Dataset gefundenen Variationen, abzüglich der ES-Scanpunkte.

Dadurch kämen beispielsweise zusätzliche Myon-ID- und Isolationsvariationen hinzu. Auch die ausgegebenen Systematiknamen könnten sich ändern.

Eine gezielte Umstellung könnte beim Pileup beispielsweise so aussehen:

```python
pileup_reweighting_2024 = [
    ReplaceVariable("CMS_PileUpUp", "CMS_pileup_2024Up"),
    ReplaceVariable("CMS_PileUpDown", "CMS_pileup_2024Down"),
]
```

Hier bleibt der **bisherige Ausgabename** erhalten. Nur der **Name der einzulesenden Ntuple-Variation** wird angepasst. Die bestehende Zuordnung zu den Prozessen kann ebenfalls erhalten bleiben.

**Den lokal vorhandenen Branch `run3_2024` habe ich geprüft**, Stand `77af7d0`. Dort stehen weiterhin beispielsweise:

```python
ReplaceVariable("CMS_PileUpUp", "PileUpUp")
```

und für JES:

```python
(f"CMS_scale_j_Total{shift}", f"jesUncTotal{shift}")
```

Diese Gruppen werden dort auch gebucht. Der Branch enthält zwar besondere 2024-Buchungen, aber **keine fertige Anpassung dieser Namen an eure revised Ntuples**.

Eine reine Umbenennung reicht außerdem nicht überall: Manche früheren TauID-/TauES-Quellen sind in euren Ntuples feiner nach Zerfallskanal und \(p_T\) aufgeteilt. Dafür müssen wir die gewünschte Zuordnung ausdrücklich festlegen.

**Für einen zum bisherigen Ablauf vergleichbaren Umbau würde ich deshalb die bestehenden Prozessgruppen behalten und gezielte 2024-Systematiklisten ergänzen.** Mein automatischer Vorschlag war dafür zu breit: Er sammelt vorhandene Variationen, bewahrt aber nicht automatisch die bisherige Auswahl und Benennung.

> Was muss ich tun, dass der Messablauf nicht verändert wird und warum

<details><summary>3 previous messages</summary>

> Ich prüfe, welche Buchungen und Prozesszuordnungen den bisherigen Messablauf festlegen. Daraus lässt sich ableiten, welche 2024-Namen wir gezielt anpassen können und wo neue Aufteilungen eine fachliche Entscheidung brauchen.
>
> <details><summary>Explored 3 files, ran a command</summary>
>
> <details><summary>Explored 3 files</summary>
>
> - Read `./smhtt_ul/shapes/produce_shapes_tauid_es.py`
> - Read `./smhtt_ul/config/shapes/variations.py`
> - Read `./smhtt_ul/tau_id_es_measurement/emb_tau_id_sfs_ul.sh`
>
> </details>
>
> - Ran `python3 - <<'PY'
> from pathlib import Path
> for sample in ['DY', 'EMB']:
>     groups = {}
>     active = False
>     current = None
>     for line in Path(f'smhtt_ul/validation_database/First_try_Run3_2024C/2024_mt_{sample}.yaml').open():
>         if line.rstrip() == 'quantities_per_vars:':
>             active = True
>             continue
>         if not active:
>             continue
>         if line and not line[0].isspace():
>             break
>         if line.startswith('    ') and not line.startswith('     ') and line.rstrip().endswith(':'):
>             current = line.strip()[:-1]
>             groups[current] = []
>         elif current and line.startswith('    - '):
>             groups[current].append(line.strip()[2:])
>     print(sample)
>     for prefix in ['CMS_pileup_', 'CMS_scale_j_Total', 'CMS_scale_j_Absolute', 'CMS_scale_met_unclustered', 'CMS_eff_m_trigger', 'singleMuonTrigger', 'CMS_scale_t_DM0', 'CMS_eff_t_id_vsJet']:
>         print(prefix, [key for key in groups if key.startswith(prefix)])
> PY`
>
> </details>
>
> System error
>
> You’ve hit your usage limit. Upgrade to Pro (https://chatgpt.com/explore/pro), visit https://chatgpt.com/settings/usage to purchase more credits or try again at 1:24 PM.
</details>

> Was muss ich tun, dass der Messablauf nicht verändert wird und warum

<details><summary>1 previous message</summary>

> System error
>
> You’ve hit your usage limit. Upgrade to Pro (https://chatgpt.com/explore/pro), visit https://chatgpt.com/settings/usage to purchase more credits or try again at 1:24 PM.
</details>

> Was muss ich tun, dass der Messablauf nicht verändert wird und warum

<details><summary>1 previous message</summary>

> System error
>
> You’ve hit your usage limit. Upgrade to Pro (https://chatgpt.com/explore/pro), visit https://chatgpt.com/settings/usage to purchase more credits or try again at 1:24 PM.
</details>

> Was muss ich tun, dass der Messablauf nicht verändert wird und warum

**Behalte die bestehende Messmethode und passe gezielt die Verbindung zu den 2024-Ntuples an.** Mein Vorschlag mit `native_shifts` war dafür zu breit, weil er zusätzliche Systematiken aufnehmen würde.

Konkret:

1. **Den automatischen Block mit `native_shifts` und `continue` nicht einfügen.**
   Behalte die bisherigen Buchungen in [produce_shapes_tauid_es.py](./smhtt_ul/shapes/produce_shapes_tauid_es.py:715). Sie legen fest, welche Unsicherheit auf welchen Prozess angewendet wird – beispielsweise Top-\(p_T\) nur auf TT.

2. **In [variations.py](./smhtt_ul/config/shapes/variations.py:429) eigene 2024-Definitionen ergänzen.**
   Bei einer eindeutigen Entsprechung änderst du den Eingabenamen. Beispiel:
   ```python
   # Bisher:
   ReplaceVariable("CMS_PileUpUp", "PileUpUp")

   # Entsprechende 2024-Eingabe:
   ReplaceVariable("CMS_PileUpUp", "CMS_pileup_2024Up")
   ```
   Der erste Name bezeichnet die ausgegebene Systematik. Der zweite wählt die vorhandene Ntuple-Variation aus.

3. **An den bestehenden Buchungsstellen für `era == "2024"` diese Listen auswählen.**
   Die bisherige Prozessauswahl bleibt dabei erhalten. Auch die Ausnahmen für `TauID_ES`, die separaten ES-Scanpunkte und die Gewichtsvariationen bleiben bestehen.

4. **Neue Aufteilungen ausdrücklich zuordnen.**
   Hier reicht Umbenennen nicht überall:
   - TauID/TES sind teilweise zusätzlich nach \(p_T\) aufgeteilt.
   - Der Myon-Trigger hat getrennte statistische und systematische Komponenten.
   - Die JES-Quellen unterscheiden sich.

   Beispielsweise wäre eine einzelne `pT20to40`-Variation kein gleichwertiger Ersatz für eine bisher über den gesamten \(p_T\)-Bereich wirkende DM0-Variation. Diese Zuordnung und ihre Korrelationen müsst ihr fachlich festlegen.

5. **Die Anpassung kontrollieren.**
   Bei identischen Eingaben müssen die nominalen Histogramme gleich bleiben. Für jede Systematik prüfst du anschließend Eingabename, betroffene Prozesse und Ausgabe.

**So bleibt der Messablauf erhalten. Ein exakt identisches Unsicherheitsmodell lässt sich wegen der neuen Run-3-Aufteilungen allerdings nicht allein durch Umbenennen garantieren.** Die QCD-Methode oder zusätzliche Embedding-Systematiken sollten wir dabei nicht nebenbei verändern.

> Ich verstehe nicht warum wir den Code nicht verwenden können wie er gerade ist

<details><summary>2 previous messages</summary>

> Der bestehende Messablauf kann bleiben. Das konkrete Hindernis sind Namen von Systematikvariationen, die der Code anfordert, die deine 2024-Ntuples aber anders benennen. Ich prüfe die aktuelle Stelle noch einmal.
>
> <details><summary>Explored 4 files, ran a command</summary>
>
> <details><summary>Explored 4 files</summary>
>
> - Read `./smhtt_ul/config/shapes/variations.py`
> - Read `./smhtt_ul/shapes/produce_shapes_tauid_es.py`
> - Read `./smhtt_ul/tau_id_es_measurement/emb_tau_id_sfs_ul.sh`
> - Read `./smhtt_ul/ntuple_processor/variations.py`
>
> </details>
>
> - Ran `python3 - <<'PY'
> from pathlib import Path
> active = False
> names = set()
> for line in Path('smhtt_ul/validation_database/First_try_Run3_2024C/2024_mt_DY.yaml').open():
>     if line.rstrip() == 'quantities_per_vars:':
>         active = True
>         continue
>     if not active:
>         continue
>     if line and not line[0].isspace():
>         break
>     if line.startswith('    ') and not line.startswith('     ') and line.rstrip().endswith(':'):
>         names.add(line.strip()[:-1])
> for name in ['PileUpUp', 'CMS_pileup_2024Up']:
>     print(name, 'vorhanden:', name in names)
> PY`
>
> </details>
</details>

**Wir können den bisherigen Messablauf weiterverwenden. Der aktuelle Systematikteil verlangt aber Variationen, die unter diesen Namen in deinen Dateien fehlen.**

Das habe ich gerade erneut geprüft:

```text
Code verlangt:       PileUpUp
In deinen Ntuples:   CMS_pileup_2024Up
```

Der Code sucht exakt nach `PileUpUp`. Er erkennt nicht selbstständig, dass die entsprechende 2024-Variation anders heißt. Bei einem fehlenden Namen bricht er mit `NameError` ab.

Für dieses Beispiel genügt deshalb die Anpassung:

```python
# Aktuell:
ReplaceVariable("CMS_PileUpUp", "PileUpUp")

# Passend zu deinen 2024-Ntuples:
ReplaceVariable("CMS_PileUpUp", "CMS_pileup_2024Up")
```

**Dabei bleibt die Berechnung dieselbe:** Für denselben Prozess wird ein Pileup-Up-Histogramm erzeugt. Es wird lediglich die tatsächlich vorhandene Eingabe ausgewählt.

Diese Zuordnung müssen wir für die übrigen angeforderten Systematiken ebenfalls prüfen. Wo Run 3 eine andere Aufteilung verwendet, braucht es zusätzlich eine Entscheidung über diese Zuordnung.

**Der automatische `native_shifts`-Block ist dafür keine Voraussetzung.** Wir können die vorhandenen Buchungen behalten und gezielt auf eure Eingaben abstimmen. Eine Änderung der QCD-Methode oder des grundsätzlichen Messablaufs ist dafür nicht erforderlich.

> Wo steht im Code nach welchen Systematiken er sucht ?

<details><summary>2 previous messages</summary>

> Ich zeige dir die drei Stellen: wo die Systematikgruppen gebucht werden, wo ihre Namen definiert sind und wo der Code prüft, ob sie im Ntuple vorhanden sind.
>
> <details><summary>Explored 4 files, a search</summary>
>
> - Read `./smhtt_ul/ntuple_processor/variations.py`
> - Read `./smhtt_ul/tau_id_es_measurement/emb_tau_id_sfs_ul.sh`
> - Searched for `^from config.shapes import variations|^import config.shapes.variations` in `produce_shapes_tauid_es.py`
> - Read `./smhtt_ul/shapes/produce_shapes_tauid_es.py`
> - Read `./smhtt_ul/config/shapes/variations.py`
>
> </details>
</details>

**Die Auswahl der Systematiken steht in `produce_shapes_tauid_es.py`; ihre konkreten Namen stehen in `config/shapes/variations.py`.**

1. **Welche Systematikgruppen berechnet werden**

   In [produce_shapes_tauid_es.py ab Zeile 715](./smhtt_ul/shapes/produce_shapes_tauid_es.py:715) beginnt:

   ```python
   if not args.skip_systematic_variations:
   ```

   Darunter stehen die Buchungen, beispielsweise:

   ```python
   _book_histogram(
       processes=simulatedProcsDS[channel],
       variations=[
           variations.met_unclustered,
           variations.pileup_reweighting,
       ],
   )
   ```

   `processes` bestimmt die betroffenen Prozesse, `variations` die angeforderten Systematikgruppen.

2. **Nach welchen konkreten Namen gesucht wird**

   Die Gruppe `pileup_reweighting` ist in [variations.py:429](./smhtt_ul/config/shapes/variations.py:429) definiert:

   ```python
   pileup_reweighting = [
       ReplaceVariable("CMS_PileUpUp", "PileUpUp"),
       ReplaceVariable("CMS_PileUpDown", "PileUpDown"),
   ]
   ```

   **Das zweite Argument** ist jeweils der gesuchte Ntuple-Variationsname: hier `PileUpUp` beziehungsweise `PileUpDown`.

   Weitere Definitionen findest du dort unter `jet_es`, `met_unclustered`, `tau_es_1prong`, `tau_id_eff_lt` und `trigger_eff_mt`.

3. **Wo die Verfügbarkeit geprüft wird**

   In [ntuple_processor/variations.py:74](./smhtt_ul/ntuple_processor/variations.py:74):

   ```python
   if self.variation not in unit.dataset.quantities_per_vars:
       # Fehlermeldung …
       raise NameError
   ```

   Dort wird geprüft, ob beispielsweise `PileUpUp` tatsächlich in den eingelesenen Variationsmetadaten vorkommt.

> Und was ist das Problem an u nseren ntuples ? WIe hast du da ein Problem gesehen ?

<details><summary>2 previous messages</summary>

> Das gefundene Problem ist eine Abweichung zwischen den angeforderten und den gespeicherten Variationsnamen. Ich zeige dir den Vergleich mit euren Validierungsmetadaten; die entfernten ROOT-Dateien habe ich hier nicht selbst geöffnet.
>
> <details><summary>Explored 2 files, a search, ran a command</summary>
>
> <details><summary>Explored 2 files, a search</summary>
>
> - Read `./smhtt_ul/config/shapes/variations.py`
> - Read `./smhtt_ul/ntuple_processor/booking.py`
> - Searched for `get_quantities_per_variation\(|quantities_per_vars=validation_dict` in `booking.py`
>
> </details>
>
> - Ran `python3 - <<'PY'
> from pathlib import Path
> path = Path('smhtt_ul/validation_database/First_try_Run3_2024C/2024_mt_DY.yaml')
> variations = {}
> active = False
> current = None
> for line in path.open():
>     if line.rstrip() == 'quantities_per_vars:':
>         active = True
>         continue
>     if not active:
>         continue
>     if line and not line[0].isspace():
>         break
>     if line.startswith('    ') and not line.startswith('     ') and line.rstrip().endswith(':'):
>         current = line.strip()[:-1]
>         variations[current] = []
>     elif current and line.startswith('    - '):
>         variations[current].append(line.strip()[2:])
> print('Quelle:', path)
> for requested, available in [('PileUpUp', 'CMS_pileup_2024Up'), ('jesUncTotalUp', 'CMS_scale_j_TotalUp')]:
>     print('Angefordert:', requested, '| vorhanden:', requested in variations)
>     print('2024-Name:', available, '| vorhanden:', available in variations)
>     print('Betroffene Groessen:', variations.get(available))
> PY`
>
> </details>
</details>

**Ich habe keinen Defekt eurer Ntuples festgestellt. Nachgewiesen ist eine Abweichung zwischen den Namen im Analysecode und den Namen eurer Produktion.**

So habe ich das erkannt:

1. **Im Analysecode nachgesehen**, was angefordert wird. In [config/shapes/variations.py:430](./smhtt_ul/config/shapes/variations.py:430) steht:
   ```python
   ReplaceVariable("CMS_PileUpUp", "PileUpUp")
   ```
   Der Code erwartet also eine Ntuple-Variation namens **`PileUpUp`**.

2. **Eure gespeicherten Validierungsmetadaten geprüft**, konkret [2024_mt_DY.yaml](./smhtt_ul/validation_database/First_try_Run3_2024C/2024_mt_DY.yaml). Dort steht:
   ```yaml
   quantities_per_vars:
       CMS_pileup_2024Up:
       - puweight
   ```
   Diese Information wird beim Validieren aus den Branch-Namen der ROOT-Dateien aufgebaut.

3. **Die Namen verglichen:**

   | Im Code angefordert | In euren Metadaten vorhanden |
   |---|---|
   | `PileUpUp` | `CMS_pileup_2024Up` |
   | `jesUncTotalUp` | `CMS_scale_j_TotalUp` |

   Die Namen links fehlen; die Namen rechts sind vorhanden.

**Das Problem liegt damit zunächst in der Zuordnung im Analysecode:** Er verlangt andere Namen als eure Dateien bereitstellen. Das sagt nichts darüber aus, dass die physikalischen Inhalte falsch wären.

Diese Feststellung beruht auf euren gespeicherten Metadaten und dem Quellcode. Die entfernten ROOT-Dateien habe ich hier nicht selbst neu geöffnet.

> Okay ist das nur in den friends files oder tatsächlich in unsern ntuples

<details><summary>2 previous messages</summary>

> Ich prüfe im Reader, ob `quantities_per_vars` aus dem Haupt-Ntuple oder aus den Friend-Dateien befüllt wird.
>
> <details><summary>Explored a file, ran a command</summary>
>
> <details><summary>Explored a file</summary>
>
> - Read `./smhtt_ul/ntuple_processor/booking.py`
>
> </details>
>
> - Ran `python3 - <<'PY'
> from pathlib import Path
> p = Path('smhtt_ul/validation_database/First_try_Run3_2024C/2024_mt_DY.yaml')
> wanted = {'puweight__CMS_pileup_2024Up', 'puweight__PileUpUp', 'mt_1__CMS_scale_j_TotalUp'}
> section = None
> found = {key: {} for key in ['varset', 'friends_varset']}
> for line in p.open():
>     if line and not line[0].isspace():
>         section = line.split(':', 1)[0]
>     if section in found:
>         value = line.strip().split(':', 1)[0]
>         if value in wanted:
>             found[section][value] = True
> for section, values in found.items():
>     print(section)
>     for name in sorted(wanted):
>         print(' ', name, ':', name in values)
> PY`
>
> </details>
</details>

**Die hier besprochenen Systematiken stehen laut eurer Validierungsdatei tatsächlich in den Haupt-Ntuples.**

Ich habe beide Listen getrennt geprüft:

| Branch | Haupt-Ntuple (`varset`) | Friends (`friends_varset`) |
|---|---|---|
| `puweight__CMS_pileup_2024Up` | vorhanden | nicht vorhanden |
| `mt_1__CMS_scale_j_TotalUp` | vorhanden | nicht vorhanden |

Auch `quantities_per_vars` wird im Reader ausdrücklich **aus dem Haupt-Ntuple** aufgebaut – siehe [booking.py:446](./smhtt_ul/ntuple_processor/booking.py:446). Die Friends werden danach separat eingelesen.

Die Namensabweichung betrifft somit die Systematik-Konfiguration gegenüber euren Haupt-Ntuples. Eine Änderung der XSEC-Friends würde diese Abweichung nicht beheben.

> Und welche Variations will der Code alles und welche haben wir so nicht mit dem gleichen Namen ?

<details><summary>3 previous messages</summary>

> Ich stelle für deinen aktuellen `mt`-/`TauID_ES`-Aufruf zusammen, welche Variationen angefordert werden, und vergleiche sie pro Samplegruppe mit den Validierungsmetadaten. Dabei führe ich die zusätzlich im Python-Code berechneten Gewichtsvariationen separat auf.
>
> <details><summary>Explored 4 files, ran a command</summary>
>
> <details><summary>Explored 10 files</summary>
>
> - Read `./smhtt_ul/shapes/produce_shapes_tauid_es.py`
> - Read `./smhtt_ul/make_sfs_18.sh`
> - Read `./smhtt_ul/tau_id_es_measurement/emb_tau_id_sfs_ul.sh`
> - Read `./smhtt_ul/config/shapes/variations.py`
> - Read `./smhtt_ul/config/shapes/variations.py`
> - Read `./smhtt_ul/config/shapes/variations.py`
> - Read `./smhtt_ul/config/shapes/variations.py`
> - Read `./smhtt_ul/config/shapes/variations.py`
> - Read `./smhtt_ul/config/shapes/variations.py`
> - Read `./smhtt_ul/shapes/produce_shapes_tauid_es.py`
>
> </details>
>
> - Ran `python3 - <<'PY'
> import ast
> from collections import defaultdict
> from pathlib import Path
> from types import SimpleNamespace
>
> cfg_path = Path('smhtt_ul/config/shapes/variations.py')
> cfg = ast.parse(cfg_path.read_text())
> groups_to_load = {'SHIFT_DIRECTIONS','jet_es','recoil_resolution','recoil_response','met_unclustered','pileup_reweighting','top_pt','tau_es_3prong','tau_es_3prong1pizero','tau_es_1prong','tau_es_1prong1pizero','jet_to_tau_fake','tau_id_eff_lt','mu_fake_es_inc','trigger_eff_mt','zll_mt_fake_rate_up','zll_mt_fake_rate_down','zll_mt_fake_rate'}
> def ctor(kind):
>     return lambda *args: {'kind': kind, 'args': args}
> ns = {kind: ctor(kind) for kind in ['ReplaceVariable','SquareWeight','RemoveWeight','AddWeight','Weight']}
> line_numbers = {}
> for node in cfg.body:
>     if isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and t.id in groups_to_load for t in node.targets):
>         exec(compile(ast.Module(body=[node], type_ignores=[]), '<selected_definitions>', 'exec'), ns)
>         for target in node.targets:
>             if isinstance(target, ast.Name):
>                 line_numbers[target.id] = node.lineno
> assert groups_to_load <= ns.keys()
> procS = set('data emb ztt zl zj ttt ttl ttj stt stl stj vvt vvl vvj w'.split())
> jetf = set('zj ttj stj vvj w'.split())
> lep = set('zl ttl stl vvl'.split())
> true = set('ztt ttt stt vvt'.split())
> records = []
> def record(processes, variations):
>     names = []
>     for values in variations:
>         names.extend(values if isinstance(values, list) else [values])
>     records.append((processes, names, [next((name for name in groups_to_load if ns.get(name) is values), '?') for values in variations]))
> producer = ast.parse(Path('smhtt_ul/shapes/produce_shapes_tauid_es.py').read_text())
> main = next(n for n in producer.body if isinstance(n, ast.FunctionDef) and n.name == 'main')
> channel_loop = next(n for n in main.body if isinstance(n, ast.For) and isinstance(n.target, ast.Name) and n.target.id == 'channel' and any(isinstance(sub, ast.If) and isinstance(sub.test, ast.UnaryOp) and isinstance(sub.test.operand, ast.Attribute) and sub.test.operand.attr == 'skip_systematic_variations' for sub in n.body))
> block = next(n for n in channel_loop.body if isinstance(n, ast.If) and isinstance(n.test, ast.UnaryOp) and isinstance(n.test.operand, ast.Attribute) and n.test.operand.attr == 'skip_systematic_variations')
> ctx = {'args': SimpleNamespace(era='2024', special_analysis='TauID_ES', skip_systematic_variations=False), 'channel':'mt', 'procS':procS, 'simulatedProcsDS':{'mt':jetf | lep | true}, 'jetFakesDS':{'mt':jetf}, 'leptonFakesS':lep, 'trueTauBkgS':true, 'signalsS':set(), 'embS':{'emb'}, 'dataS':{'data'}, 'variations':SimpleNamespace(**ns), '_book_histogram':record}
> exec(compile(ast.Module(body=[block], type_ignores=[]), '<actual_booking_block>', 'exec'), ctx)
>
> def metadata(sample):
>     keys = {}
>     varset = set()
>     section = None
>     current = None
>     for line in Path(f'smhtt_ul/validation_database/First_try_Run3_2024C/2024_mt_{sample}.yaml').open():
>         if line and not line[0].isspace():
>             section = line.split(':',1)[0]
>             continue
>         if section == 'quantities_per_vars':
>             if line.startswith('    ') and not line.startswith('     ') and line.rstrip().endswith(':'):
>                 current = line.strip()[:-1]
>                 keys[current] = []
>             elif current and line.startswith('    - '):
>                 keys[current].append(line.strip()[2:])
>         if section == 'varset':
>             varset.add(line.strip().split(':',1)[0])
>     return keys, varset
> caches = {sample: metadata(sample) for sample in ['DY','TT','ST','VV','W','EMB']}
> proc_sample = {p: ('DY' if p.startswith('z') else 'TT' if p.startswith('tt') else 'ST' if p.startswith('st') else 'VV' if p.startswith('vv') else 'W' if p=='w' else 'EMB') for p in procS - {'data'}}
> all_requests = []
> for processes, variations, group_names in records:
>     required = [var['args'][1] for var in variations if var['kind'] == 'ReplaceVariable']
>     formulas = [var['kind'] + ':' + str(var['args'][0]) for var in variations if var['kind'] != 'ReplaceVariable']
>     samples = sorted({proc_sample[p] for p in processes})
>     print('GROUP', ', '.join(group_names), 'lines', ','.join(str(line_numbers.get(n,'?')) for n in group_names))
>     print('PROCESSES', ', '.join(sorted(processes)))
>     print('REQUESTED', ', '.join(required) or '(formulas only)')
>     print('MATCHES', {s: [name for name in required if name in caches[s][0]] for s in samples})
>     if formulas:
>         print('FORMULAS', ', '.join(formulas))
>     all_requests.extend(required)
> print('TOTAL ReplaceVariable requests:', len(all_requests), 'UNIQUE:', len(set(all_requests)))
> print('TOTAL formula variations:', sum(var['kind'] != 'ReplaceVariable' for _, values, _ in records for var in values))
> for sample in ['DY','TT','ST','VV','W']:
>     print('ALL_MC_REQUESTS_IN', sample, ':', sorted(set(all_requests) & caches[sample][0].keys()))
> print('TOP_PT_BRANCH_IN_TT:', 'topPtReweightWeight' in caches['TT'][1])
> print('PT2_IN_ALL_MC:', all('pt_2' in caches[s][1] for s in ['DY','TT','ST','VV','W']))
> for label, tokens in [('JES',('CMS_scale_j_',)), ('Recoil',('recoil',)), ('MET',('unclustered',)), ('Pileup',('pileup',)), ('TES_Tau',('CMS_scale_t_DM',)), ('TauID',('CMS_eff_t_',)), ('Trigger',('CMS_eff_m_trigger',)), ('MuonFake',('CMS_fake_t_',))]:
>     matches = [key for key in caches['DY'][0] if any(token in key for token in tokens)]
>     print('AVAILABLE', label, ':', ', '.join(matches))
> print('EMB_OLD_REQUESTS_PRESENT:', sorted(set(all_requests) & caches['EMB'][0].keys()))
> PY`
>
> </details>
>
> Der Abgleich mit allen fünf MC-Samplegruppen ist abgeschlossen: Keiner der 90 unterschiedlichen alten Eingabenamen kommt dort exakt so vor. Es gibt jedoch zahlreiche 2024-Variationen mit anderen Namen und teils anderer Aufteilung. Vier weitere Up/Down-Variationen werden direkt durch Gewichtsformeln erzeugt und brauchen deshalb keinen gleichnamigen Ntuple-Eintrag.
</details>

Für deinen aktuellen Aufruf **`mt`, `2024`, `TauID_ES`, mit Systematiken** habe ich den aktiven Block mit den fünf MC-Validierungsdateien für **DY, TT, ST, VV und W** verglichen.

**Keiner der 90 unterschiedlichen angeforderten alten Eingabenamen ist dort exakt gleich vorhanden.** Viele entsprechende 2024-Variationen existieren aber unter anderen Namen oder mit einer anderen Aufteilung.

Die Auswahl steht in [produce_shapes_tauid_es.py:715](./smhtt_ul/shapes/produce_shapes_tauid_es.py:715), die Definitionen in [config/shapes/variations.py](./smhtt_ul/config/shapes/variations.py:429).

`{Up,Down}` bedeutet im Folgenden jeweils zwei Namen.

| Gruppe | Aktuell angeforderte Eingaben | Vorhandene 2024-Namen beziehungsweise Aufteilung |
|---|---|---|
| Pileup | `PileUp{Up,Down}` | `CMS_pileup_2024{Up,Down}` |
| Recoil-Auflösung | `metRecoilResolution{Up,Down}` | `CMS_res_met_recoil_resolution_2024{Up,Down}` |
| Recoil-Antwort | `metRecoilResponse{Up,Down}` | `CMS_scale_met_recoil_response_2024{Up,Down}` |
| Unclustered MET | `metUnclusteredEn{Up,Down}` | `CMS_scale_met_unclustered_energy{Up,Down}_2024` |
| Tau-Energieskala | `tauEsDM0{Up,Down}`, `tauEsDM10{Up,Down}`, `tauEsDM11{Up,Down}` | Nach DM, Generatorzuordnung und teilweise \(p_T\) aufgeteilt |
| TauID | `vsJetTauDM0{Up,Down}`, `vsJetTauDM10{Up,Down}`, `vsJetTauDM11{Up,Down}` | Nach DM und \(p_T\) aufgeteilt |
| Myon→Tau-Energieskala | `tauMuFakeEs{Up,Down}` | `CMS_scale_t_DM<DM>_genMuon_2024{Up,Down}` |
| Myontrigger | `singleMuonTriggerSF{Up,Down}` | `CMS_eff_m_trigger_stat_2024{UP,DOWN}` und `CMS_eff_m_trigger_syst{UP,DOWN}` |
| Myon→Tau-Fakerate | `vsMuWheel<1–5>{Up,Down}` | `CMS_fake_t_DeepTau2018v2p5_VSmu_wheel<1–5>_2024{Up,Down}` |

Für TauES und TauID sind beispielsweise vorhanden:

```text
CMS_scale_t_DM0_genTau_pT20to40_2024Up
CMS_scale_t_DM0_genTau_pT40to60_2024Up
CMS_scale_t_DM0_genTau_pT60toInf_2024Up

CMS_eff_t_DeepTau2018v2p5_VSjet_DM0_pT20to40_2024Up
CMS_eff_t_DeepTau2018v2p5_VSjet_DM0_pT40to60_2024Up
CMS_eff_t_DeepTau2018v2p5_VSjet_DM0_pT60toInf_2024Up
```

Diese gibt es jeweils auch für `Down` und die DMs `1`, `10`, `11`. **Das sind deshalb nicht überall reine Eins-zu-eins-Umbenennungen.**

Bei **JES** fordert [die aktuelle Liste](./smhtt_ul/config/shapes/variations.py:491) jeweils `jesUnc<Quelle>Up` und `jesUnc<Quelle>Down` für diese **28 Quellen**:

```text
Total                 SinglePionECAL
SinglePionHCAL        AbsoluteMPFBias
AbsoluteScale         Fragmentation
PileUpDataMC          RelativeFSR
PileUpPtRef           AbsoluteStat
TimePtEta             RelativeStatFSR
FlavorQCD             PileUpPtEC1
PileUpPtBB            RelativePtBB
RelativeJEREC1        RelativePtEC1
RelativeStatEC        RelativePtHF
PileUpPtHF            RelativeJERHF
RelativeStatHF        PileUpPtEC2
RelativeJEREC2        RelativePtEC2
RelativeBal           RelativeSample
```

**Alle 56 so gebildeten Namen fehlen gleichnamig.** Eure Ntuples enthalten stattdessen `CMS_scale_j_<Quelle>{Up,Down}` mit diesen zwölf Quellen:

```text
Total, Absolute, Absolute_2024,
BBEC1, BBEC1_2024, EC2, EC2_2024,
FlavorQCD, HF, HF_2024, RelativeBal, RelativeSample_2024
```

Zusätzlich berechnet der Code **vier Gewichtsvariationen direkt in Python**:

| Gruppe | Ausgabenamen | Berechnung |
|---|---|---|
| Top-\(p_T\) | `CMS_htt_ttbarShape{Up,Down}` | Gewicht quadrieren beziehungsweise entfernen |
| Jet→Tau-Fake | `CMS_fake_j_Era{Up,Down}` | Zusätzliches \(p_T\)-abhängiges Gewicht |

Diese vier benötigen **keinen gleichnamigen Systematik-Branch**.

Zwei Besonderheiten der aktuellen Konfiguration:

- Die **DM1-Definitionen verwenden bei TauES und TauID ebenfalls die DM0-Eingabenamen**. Daher gibt es 94 `ReplaceVariable`-Einträge, aber nur 90 unterschiedliche Eingabenamen.
- `singleMuonTriggerSFUp/Down` ist im **Embedding-Cache** vorhanden. Die aktive Triggerbuchung fordert diese Namen allerdings für **MC** an, wo sie fehlen.

Der separate Embedding-ES-Scan mit `EMBtauESshift_*` sowie die Kontrollregionen `same_sign` und `anti_iso` kommen zusätzlich hinzu; sie sind nicht Teil dieser Liste der normalen Up/Down-Systematiken.

> Brauche ich die alle für meine TauID und Es messung ?

<details><summary>3 previous messages</summary>

> Nicht automatisch alle. Entscheidend ist, welche Unsicherheiten eure Signal- und Hintergrundvorhersagen beeinflussen und wie sie im Fit behandelt werden. Ich gleiche das mit dem bisherigen `TauID_ES`-Ablauf und einer CMS-Referenz ab.
>
> <details><summary>Searched the web</summary>
>
> Searched the web for `site.cms-results.web.cern.ch tau identification energy scale measurement systematic uncertainties muon tau DeepTau ...`
>
> </details>
>
> <details><summary>Explored 3 searches, a list, searched the web</summary>
>
> Searched the web for `https://arxiv.org/html/2511.05468v2`
>
> Searched the web for `'Systematic uncertainties'`
>
> <details><summary>Explored 3 searches, a list</summary>
>
> - Listed files in `smhtt_ul`
> - Searched for `(tau.?id.*\.(cpp|cc|py)$|datacard|systematic|combine)`
> - Searched for `CMS_scale_j_|CMS_PileUp|CMS_eff_m_trigger|CMS_scale_t_|CMS_htt_ttbarShape|CMS_fake_j_` in `tau_id_es_measurement`
> - Searched for `mt_1|btag|njets` in `channel_selection.py`
>
> </details>
>
> </details>
</details>

**Nein, nicht automatisch jede einzelne Variation aus der Liste.** Die Liste zeigt zunächst, was der bisherige Code anfordert – sie ist keine verbindliche Pflichtliste für eure 2024-Messung.

Für dich sind drei Dinge zu unterscheiden:

| Bestandteil | Warum er gebraucht wird |
|---|---|
| **Embedding-ES-Scan** | Liefert unterschiedliche Signalformen, aus denen ihr die Tau-Energieskala bestimmt. |
| **TauID-SF als Fitparameter** | Beschreibt die gesuchte Korrektur der Identifikationseffizienz. |
| **Systematische Unsicherheiten** | Beschreiben andere mögliche Änderungen von Signal und Hintergründen, die der Fit berücksichtigen muss. |

**Auch Hintergrundunsicherheiten sind relevant für eine Tau-Messung.** Wenn beispielsweise die W+Jets-Vorhersage falsch ist, könnte der Fit diese Abweichung durch einen anderen TauID-SF ausgleichen. Deshalb berücksichtigt auch die CMS-Referenzmessung Unsicherheiten der Ereigniszahlen und der `m_vis`-Formen. [CMS-Messung, Abschnitt 6.1](https://arxiv.org/html/2511.05468v2)

Das heißt aber beispielsweise **nicht, dass ihr zwingend alle 28 historischen JES-Quellen benötigt**. Dafür braucht ihr die passende 2024-Aufteilung und ihre vorgesehene Behandlung im Fit.

Für euren Umbau würde ich deshalb:

1. Die bisherigen Systematikgruppen als Ausgangspunkt behalten.
2. Ihre passenden 2024-Entsprechungen bestimmen.
3. Mit der **Datacard – der Konfiguration des Fits –** abgleichen, welche davon tatsächlich verwendet werden.

Eine endgültige Auswahl kann ich aus den Ntuple-Branches allein nicht begründen. Der lokale Histogrammproduzent zeigt die Buchungen; die eigentliche Datacard wird bei euch durch das externe Programm `MorphingTauID2017` erstellt. **Zusätzliche Histogramme werden nicht automatisch zu zusätzlichen Fitunsicherheiten.**

> aber wie ist das im branch run3_2024 gelöst ?

<details><summary>3 previous messages</summary>

> Ich prüfe im Branch `run3_2024` die Definitionen und die Stellen, an denen sie gebucht werden. So lässt sich zeigen, was dort für 2024 angepasst wurde und welche älteren Namen noch verwendet werden.
>
> <details><summary>Ran 3 commands</summary>
>
> - Ran `git -c safe.directory=/home/sebastian/mnt/work/Embedding/SMHTT_UL/smhtt_ul show run3_2024:shapes/produce_shapes.py | rg -n -A 11 -B 6 'if not args.skip_systematic_variations|variations.pileup_reweighting|"2024" in args.era|variations.jet_es|variations.TauEnergyScale|variations.tau_id_eff_lt'`
> - Ran `git -c safe.directory=/home/sebastian/mnt/work/Embedding/SMHTT_UL/smhtt_ul show run3_2024:tau_id_es_measurement/emb_tau_id_sfs_ul.sh | rg -n -A 6 -B 6 'produce_shapes|skip-systematic|special-analysis|MODE.*CONTROL'`
> - Ran `git -c safe.directory=/home/sebastian/mnt/work/Embedding/SMHTT_UL/smhtt_ul rev-parse run3_2024 origin/run3_2024
> git -c safe.directory=/home/sebastian/mnt/work/Embedding/SMHTT_UL/smhtt_ul show run3_2024:config/shapes/variations.py | rg -n -A 9 -B 2 '^pileup_reweighting|^jet_es =|^btagging_2024|^tau_id_eff_lt =|^trigger_eff_mt =|^met_unclustered ='`
>
> </details>
>
> <details><summary>Ran a command</summary>
>
> - Ran `git -c safe.directory=/home/sebastian/mnt/work/Embedding/SMHTT_UL/smhtt_ul show run3_2024:shapes/produce_shapes_tauid_es.py | rg -n -A 8 -B 5 'skip_systematic_variations:|"2024"|pileup_reweighting|from config.shapes.variations import'`
>
> </details>
</details>

Im geprüften Branch **`run3_2024`**, Stand `77af7d0`, sieht es konkret so aus:

1. **Der dortige CONTROL-Aufruf überspringt die normalen Systematiken.**

   In `tau_id_es_measurement/emb_tau_id_sfs_ul.sh`, Zeilen 127–128, steht:

   ```bash
   --skip-systematic-variations \
   --special-analysis "TauID" \
   ```

   Dadurch wird der normale Up/Down-Systematikblock nicht ausgeführt. Dein aktueller Aufruf verwendet dagegen `TauID_ES` und hat das Überspringen entfernt.

2. **Bei eingeschalteten Systematiken verwendet der Branch weiterhin explizite Listen mit älteren Eingabenamen.**

   Beispielsweise steht dort in `config/shapes/variations.py:393`:

   ```python
   ReplaceVariable("CMS_PileUpUp", "PileUpUp")
   ```

   Und bei JES:

   ```python
   (f"CMS_scale_j_Total{shift}", f"jesUncTotal{shift}")
   ```

   Eine automatische Übersetzung zu euren Namen wie `CMS_pileup_2024Up` gibt es dort nicht.

3. **Es gibt einzelne 2024-Anpassungen im allgemeinen Shape-Produzenten.**

   `shapes/produce_shapes.py:801` wählt für 2024/2025 beispielsweise `btagging_2024`. Die übrigen genannten alten Eingabenamen bleiben jedoch bestehen. Das ist außerdem ein anderer Produzent als dein `produce_shapes_tauid_es.py`.

**Für eure revised Ntuples liefert dieser Branch somit keine fertige Systematik-Konfiguration zum Übernehmen.** Sein CONTROL-Aufruf umgeht den betreffenden Block. Sobald ihr – wie gewünscht – die normalen Systematiken einschaltet, müssen die angeforderten Namen zu euren Ntuples passen.

> Bricht der Code sonst ab ?

**Ja. Sobald der Code eine fehlende Variation anfordert, bricht die Histogrammproduktion ab.**

Beispielsweise wird `jesUncTotalUp` angefordert, das in euren 2024-Metadaten fehlt. In [ntuple_processor/variations.py:74](./smhtt_ul/ntuple_processor/variations.py:74) passiert dann:

```python
if self.variation not in unit.dataset.quantities_per_vars:
    # Fehlermeldung ausgeben
    raise NameError
```

Fehlende Variationen werden also **nicht automatisch übersprungen oder umbenannt**.

Mit `--skip-systematic-variations` wird dieser Systematikblock übersprungen. Ohne dieses Flag müssen die angeforderten Namen passen, damit der Lauf weiterkommt.

> Liste mir kurz wo die Variations die gebraucht werden alle stehen und welche Zeilen Code sie aufrufen und warum wir variations brauchen ujd was der Unterschied zu ohne ist

<details><summary>2 previous messages</summary>

> Ich prüfe die aktuellen Zeilennummern und fasse dir die Definitions- und Aufrufstellen kompakt zusammen.
>
> <details><summary>Explored 3 files, 3 searches</summary>
>
> - Read `./smhtt_ul/shapes/produce_shapes_tauid_es.py`
> - Read `./smhtt_ul/ntuple_processor/variations.py`
> - Searched for `skip-systematic-variations` in `produce_shapes_tauid_es.py`
> - Searched for `^(pileup_reweighting|jet_es|recoil_resolution|recoil_response|met_unclustered|top_pt|tau_es_3prong|tau_es_3prong1pizero|tau_es_1prong|tau_es_1prong1pizero|jet_to_tau_fake|tau_id_eff_lt|mu_fake_es_inc|trigger_eff_mt|zll_mt_fake_rate|same_sign|anti_iso_lt_no_ff)\s*=` in `variations.py`
> - Read `./smhtt_ul/shapes/produce_shapes_tauid_es.py`
> - Searched for `tauESvariations|add_tauES_datasets|TauES_TauID_histogram_booking|EMBtauESshift|special-analysis TauID_ES|skip-systematic-variations` in `produce_shapes_tauid_es.py`
>
> </details>
</details>

Für deinen aktuellen **`mt / 2024 / TauID_ES`-Aufruf** stehen die Gruppen hier:

**Definition:** `config/shapes/variations.py`
**Aufruf:** `shapes/produce_shapes_tauid_es.py`

| Variation | Definition, Zeile | Aufruf, Zeile |
|---|---:|---:|
| Jet-Energieskala | [491](./smhtt_ul/config/shapes/variations.py:491) | [732](./smhtt_ul/shapes/produce_shapes_tauid_es.py:732) |
| Recoil-Auflösung/-Antwort | [561 ff.](./smhtt_ul/config/shapes/variations.py:561) | [749](./smhtt_ul/shapes/produce_shapes_tauid_es.py:749) |
| Unclustered MET | [555](./smhtt_ul/config/shapes/variations.py:555) | [753](./smhtt_ul/shapes/produce_shapes_tauid_es.py:753) |
| Pileup | [429](./smhtt_ul/config/shapes/variations.py:429) | [753](./smhtt_ul/shapes/produce_shapes_tauid_es.py:753) |
| Top-\(p_T\) | [1180](./smhtt_ul/config/shapes/variations.py:1180) | [764](./smhtt_ul/shapes/produce_shapes_tauid_es.py:764) |
| TauES für MC-Beiträge | [437 ff.](./smhtt_ul/config/shapes/variations.py:437) | [797 ff.](./smhtt_ul/shapes/produce_shapes_tauid_es.py:797) |
| Jet→Tau-Fake | [725](./smhtt_ul/config/shapes/variations.py:725) | [807](./smhtt_ul/shapes/produce_shapes_tauid_es.py:807) |
| TauID für MC-Beiträge | [669](./smhtt_ul/config/shapes/variations.py:669) | [838](./smhtt_ul/shapes/produce_shapes_tauid_es.py:838) |
| Myon→Tau-Energieskala | [616](./smhtt_ul/config/shapes/variations.py:616) | [858](./smhtt_ul/shapes/produce_shapes_tauid_es.py:858) |
| Myontrigger | [755](./smhtt_ul/config/shapes/variations.py:755) | [862](./smhtt_ul/shapes/produce_shapes_tauid_es.py:862) |
| Myon→Tau-Fakerate | [752](./smhtt_ul/config/shapes/variations.py:752) | [872](./smhtt_ul/shapes/produce_shapes_tauid_es.py:872) |

**Warum brauchen wir Variationen?**
Sie zeigen, wie sich Ereigniszahlen und Verteilungsformen bei unsicheren Kalibrierungen oder Gewichten ändern. Der Fit kann damit deren Einfluss berücksichtigen, statt beispielsweise eine Hintergrundabweichung vollständig durch deinen TauID-SF auszugleichen. Welche davon tatsächlich verwendet werden, legt die Datacard fest.

**Mit und ohne diese Systematiken:**

- **Mit:** Zusätzlich zu den nominalen Histogrammen werden die jeweiligen Up/Down-Histogramme vorbereitet.
- **Ohne**, über `--skip-systematic-variations`: Der Block ab [Zeile 715](./smhtt_ul/shapes/produce_shapes_tauid_es.py:715) wird übersprungen. Diese Up/Down-Vorlagen fehlen dann.

**Dein Embedding-ES-Scan bleibt davon getrennt:** Er wird bei [Zeile 574](./smhtt_ul/shapes/produce_shapes_tauid_es.py:574) vorbereitet und durch diesen Schalter nicht abgeschaltet. Auch die SS-/AntiIso-Kontrollregionen werden separat gebucht.

> wo sehe ich in meinen ntuplen wie die heißen bzw woher hast du das ?

<details><summary>2 previous messages</summary>

> Die Namen stehen als Endungen der Branch-Namen im ROOT-Ntuple. Ich habe sie aus euren gespeicherten Validierungsmetadaten gelesen. Ich zeige dir die genauen Zeilen und einen Befehl, mit dem du sie direkt in einer ROOT-Datei auflisten kannst.
>
> <details><summary>Explored a file, a search, ran a command</summary>
>
> <details><summary>Explored a search</summary>
>
> - Searched for `^    - puweight$|^    CMS_pileup_2024Down:|^    CMS_pileup_2024Up:` in `2024_mt_DY.yaml`
>
> </details>
>
> - Ran `python3 - <<'PY'
> from pathlib import Path
> p = Path('smhtt_ul/validation_database/First_try_Run3_2024C/2024_mt_DY.yaml')
> wanted = {'quantities_per_vars:', 'CMS_pileup_2024Up:', 'CMS_scale_j_TotalUp:', 'varset: !!set', 'puweight__CMS_pileup_2024Up: null', 'mt_1__CMS_scale_j_TotalUp: null'}
> section = None
> first_root = None
> for number, line in enumerate(p.open(), 1):
>     stripped = line.strip()
>     if line and not line[0].isspace():
>         section = line.split(':',1)[0]
>     if section == 'files' and first_root is None and stripped.startswith('root://') and stripped.endswith(':'):
>         first_root = stripped[:-1]
>     if stripped in wanted:
>         print(f'{number}: {stripped}')
> print('Erste in diesem Cache aufgefuehrte Hauptdatei:')
> print(first_root)
> PY
> nl -ba smhtt_ul/ntuple_processor/booking.py | sed -n '360,369p'`
>
> <details><summary>Explored 3 files</summary>
>
> - Read `./smhtt_ul/validation_database/First_try_Run3_2024C/2024_mt_DY.yaml`
> - Read `./smhtt_ul/validation_database/First_try_Run3_2024C/2024_mt_DY.yaml`
> - Read `./smhtt_ul/validation_database/First_try_Run3_2024C/2024_mt_DY.yaml`
>
> </details>
>
> </details>
</details>

**Direkt im Ntuple stehen sie in den Branch-Namen hinter `__`.** Zum Beispiel:

```text
puweight__CMS_pileup_2024Up
│         └─ Variationsname
└─ veränderte Größe
```

Ich habe eure gespeicherte Validierungsdatei ausgewertet:

- [Zeile 10196](./smhtt_ul/validation_database/First_try_Run3_2024C/2024_mt_DY.yaml:10196): Variationsname unter `quantities_per_vars`.
- [Zeile 18643](./smhtt_ul/validation_database/First_try_Run3_2024C/2024_mt_DY.yaml:18643): vollständiger Branch-Name unter `varset`.

Der Reader baut diese Listen aus den ROOT-Branches auf: [booking.py:360](./smhtt_ul/ntuple_processor/booking.py:360).

**Direkt aus einer eurer ROOT-Dateien anzeigen** kannst du die Namen in eurer ROOT-Umgebung, aus dem Ordner `smhtt_ul`:

```bash
python3 - <<'PY'
import ROOT
import yaml

with open("validation_database/First_try_Run3_2024C/2024_mt_DY.yaml") as handle:
    metadata = yaml.safe_load(handle)

# Erste Haupt-Ntuple-Datei aus der Validierung auswählen.
url = next(iter(metadata["files"]))
f = ROOT.TFile.Open(url)
if not f or f.IsZombie():
    raise RuntimeError(f"Datei konnte nicht geöffnet werden: {url}")

tree = f.Get("ntuple")
names = [leaf.GetName() for leaf in tree.GetListOfLeaves()]
variations = sorted({name.split("__", 1)[1] for name in names if "__" in name})
print("\n".join(variations))
f.Close()
PY
```

Dieser Befehl liest die Branch-Namen **direkt aus dem Haupt-Ntuple**, ohne Friends anzuhängen. Meine bisherigen Vergleiche basieren auf dem gespeicherten Validierungsergebnis.

> Sofia soll laut Jan eine Überarbeitunf von variations.py gemacht haben bzw. das naming für 2024 kennen, kannst du eine Nchricht vorfomulieren

Hi Sofia, Jan meinte, dass du `variations.py` für 2024 überarbeitet hast bzw. das aktuelle Naming kennst.

Ich übertrage gerade die TauID- und TauES-Messung auf unsere 2024C-Ntuples. Die bisherige Konfiguration erwartet beispielsweise `PileUpUp`, während die Variation bei uns `CMS_pileup_2024Up` heißt.

Hast du dazu eine aktualisierte Version, einen Branch/Commit oder eine Übersicht der Zuordnungen? Besonders bei den neu aufgeteilten TauID-/TauES-Variationen würde ich gerne wissen, welche Quellen vorgesehen sind, damit wir den bisherigen Messablauf korrekt auf 2024 übertragen.

Danke dir!

> in englisc

Hi Sofia, Jan mentioned that you’ve updated `variations.py` for 2024 or are familiar with the current naming.

I’m adapting the TauID and TauES measurement to our 2024C ntuples. The existing configuration expects names like `PileUpUp`, whereas our ntuples contain `CMS_pileup_2024Up`.

Do you have an updated version, a branch/commit, or an overview of the mappings? I’d particularly like to understand how to handle the more finely split TauID/TauES variations while preserving the existing measurement procedure.

Thanks!

> Hilft dir das eigentlich ? [https://github.com/KIT-CMS/TauAnalysis-CROWN/blob/smhtt_run3/variations.py](https://github.com/KIT-CMS/TauAnalysis-CROWN/blob/smhtt_run3/variations.py) das ist ein branch von Sofia zu TauAnalysis in CROWN

<details><summary>5 previous messages</summary>

> Ja, das kann die fehlende Verbindung liefern. Ich vergleiche Sofias CROWN-Definitionen mit den Namen in euren Validierungsmetadaten und prüfe, wie weit sie uns bei der Anpassung der Histogramm-Konfiguration helfen.
>
> <details><summary>Searched the web</summary>
>
> Searched the web for `https://github.com/KIT-CMS/TauAnalysis-CROWN/blob/smhtt_run3/variations.py`
>
> Searched the web for `https://raw.githubusercontent.com/KIT-CMS/TauAnalysis-CROWN/smhtt_run3/variations.py`
>
> </details>
>
> <details><summary>Explored a file, a search, ran 2 commands</summary>
>
> - Ran `curl -LsS --fail --max-time 30 --output /tmp/tauanalysis_sofia_smhtt_run3_variations.py https://raw.githubusercontent.com/KIT-CMS/TauAnalysis-CROWN/smhtt_run3/variations.py`
>
> - Ran `curl -LsS --fail --max-time 30 https://raw.githubusercontent.com/KIT-CMS/TauAnalysis-CROWN/smhtt_run3/variations.py --output /tmp/tauanalysis_sofia_smhtt_run3_variations.py`
>
> <details><summary>Explored a file, a search</summary>
>
> - Read `/tmp/tauanalysis_sofia_smhtt_run3_variations.py`
> - Searched for `^(def|class) |pileup|PileUp|CMS_scale_j|jesUnc|CMS_scale_t|tauEs|VSjet|VSmu|trigger|recoil|Unclustered|unclustered|2024` in `tauanalysis_sofia_smhtt_run3_variations.py`
>
> </details>
>
> </details>
>
> <details><summary>Explored a file, ran a command</summary>
>
> <details><summary>Explored a file</summary>
>
> - Read `/tmp/tauanalysis_sofia_smhtt_run3_variations.py`
>
> </details>
>
> - Ran `python3 - <<'PY'
> from pathlib import Path
> p = Path('smhtt_ul/validation_database/First_try_Run3_2024C/2024_mt_DY.yaml')
> keys = []
> active = False
> for line in p.open():
>     if line.rstrip() == 'quantities_per_vars:':
>         active=True
>         continue
>     if active:
>         if line and not line[0].isspace():
>             break
>         if line.startswith('    ') and not line.startswith('     ') and line.rstrip().endswith(':'):
>             keys.append(line.strip()[:-1])
> for name in ['CMS_pileup_2024Up','CMS_scale_t_DM0_genTau_pT20to40_2024Up','CMS_eff_t_DeepTau2018v2p5_VSjet_DM0_pT20to40_2024Up','CMS_scale_met_unclustered_energy_2024Up','CMS_scale_met_unclustered_energyUp_2024','CMS_eff_m_trigger_2024Up','CMS_eff_m_trigger_stat_2024UP','CMS_eff_m_trigger_systUP']:
>     print(name, name in keys)
> PY`
>
> </details>
>
> Die Datei erklärt die 2024-Aufteilung für TauES und TauID nach DM und \(p_T\) sowie die Wahl zwischen vollständigen und zusammengefassten JES-Quellen. Bei Pileup und den Tau-Variationen passen die Namen zu euren Metadaten. Bei MET und Myontrigger gibt es jedoch Unterschiede zwischen dem verlinkten Stand und euren vorhandenen Ntuples.
</details>

**Ja, die Datei hilft: Sie erklärt, wie CROWN die 2024-Variationen erzeugt und benennt.** Unsere `config/shapes/variations.py` muss diese anschließend mit `ReplaceVariable` einlesen.

Ich habe den verlinkten Stand geprüft:

- **Pileup:** Dort wird `CMS_pileup_2024Up/Down` definiert – passend zu euren Metadaten. [Definition](https://github.com/KIT-CMS/TauAnalysis-CROWN/blob/smhtt_run3/variations.py#L75-L84)
- **TauES und TauID:** Die Datei zeigt ausdrücklich die Aufteilung nach **DM 0, 1, 10, 11** und **\(p_T\): 20–40, 40–60, über 60 GeV**. Das erklärt die zusätzlichen Namen in euren Ntuples. [TauES](https://github.com/KIT-CMS/TauAnalysis-CROWN/blob/smhtt_run3/variations.py#L309-L320), [TauID](https://github.com/KIT-CMS/TauAnalysis-CROWN/blob/smhtt_run3/variations.py#L409-L413)
- **JES:** Sie unterscheidet vollständige Quellen und zusammengefasste „regrouped“-Quellen. Damit wird verständlich, warum eure Ntuples eine andere Quellenliste haben als der bisherige Histogrammcode. [JES-Konfiguration](https://github.com/KIT-CMS/TauAnalysis-CROWN/blob/smhtt_run3/variations.py#L529-L610)

**Der aktuell verlinkte Stand passt allerdings nicht vollständig zu euren bereits produzierten Ntuples.** Beispielsweise:

```text
Verlinkter Code:  CMS_scale_met_unclustered_energy_2024Up
Eure Metadaten:   CMS_scale_met_unclustered_energyUp_2024
```

[MET-Definition](https://github.com/KIT-CMS/TauAnalysis-CROWN/blob/smhtt_run3/variations.py#L193-L216)

Auch der Myontrigger wird dort als kombinierte Variation definiert, während eure Metadaten getrennte Stat-/Syst-Variationen enthalten. [Trigger-Definition](https://github.com/KIT-CMS/TauAnalysis-CROWN/blob/smhtt_run3/variations.py#L622-L630)

Die gezielte Nachfrage an Sofia wäre deshalb jetzt: **Welcher Commit wurde für unsere Produktion verwendet, und welche dieser Quellen sollen in der TauID-/ES-Messung als Fitunsicherheiten behandelt werden?**

Damit können wir die bestehende Buchungsstruktur gezielt anpassen. Für die tatsächlich einzulesenden Namen bleiben eure vorhandenen Ntuple-Branches maßgeblich.

> wir haben din Crown/Tau Analysis unseren lokales CROWn verwendet, darauf kannst du zugreifen oder ? Prüfe das auch

<details><summary>7 previous messages</summary>

> Ich suche die lokale CROWN-/TauAnalysis-Version, prüfe ihren Branch, Commit und lokale Änderungen und vergleiche ihre Variationsdefinitionen mit euren 2024C-Metadaten.
>
> <details><summary>Explored a search, a list</summary>
>
> - Listed files in `CROWN`
> - Searched for `CROWN|TauAnalysis|smhtt_run3` in `setup_ul_samples.sh`
>
> </details>
>
> <details><summary>Explored 2 files, 2 searches, ran 4 commands</summary>
>
> - Ran `pwd
> rg --files -g AGENTS.md -g '!smhtt_ul/validation_database/**' /home/sebastian/mnt/work/Embedding /home/sebastian/mnt/work/CROWN /home/sebastian/mnt/work/TauAnalysis-CROWN`
>
> <details><summary>Explored a search</summary>
>
> - Searched for `CMS_pileup|CMS_scale_met_unclustered|CMS_eff_m_trigger|singleMuonTriggerSF|singleMuTrigger|REGROUPED|CMS_scale_t_DM|CMS_eff_t_DeepTau` in `variations.py`
>
> </details>
>
> - Ran `for base in /home/sebastian/mnt/work/Embedding/Kingmaker_tauID /home/sebastian/mnt/work/Embedding/Kingmaker_tauID/KingMaker /home/sebastian/mnt/work/Embedding/Kingmaker_tauID/KingMaker/CROWN /home/sebastian/mnt/work/Embedding/Kingmaker_tauID/KingMaker/CROWN/analysis_configurations /home/sebastian/mnt/work/Embedding/Kingmaker_tauID/KingMaker/CROWN/analysis_configurations/tau; do if [ -f "$base/AGENTS.md" ]; then printf '%s\n' "$base/AGENTS.md"; cat "$base/AGENTS.md"; fi; done
> rg --files /home/sebastian/mnt/work/Embedding/Kingmaker_tauID/KingMaker/CROWN/analysis_configurations/tau -g '*variation*' -g '*embedding*' -g '*tauid*' -g '*2024*' -g AGENTS.md -g '!build/**' -g '!data/**' -g '!**/__pycache__/**'`
>
> - Ran `git -c safe.directory=/home/sebastian/mnt/work/Embedding/Kingmaker_tauID/KingMaker/CROWN -C /home/sebastian/mnt/work/Embedding/Kingmaker_tauID/KingMaker/CROWN rev-parse --show-toplevel --abbrev-ref HEAD
> git -c safe.directory=/home/sebastian/mnt/work/Embedding/Kingmaker_tauID/KingMaker/CROWN -C /home/sebastian/mnt/work/Embedding/Kingmaker_tauID/KingMaker/CROWN log -1 --format='%H%n%ad%n%s' --date=iso-strict
> git -c safe.directory=/home/sebastian/mnt/work/Embedding/Kingmaker_tauID/KingMaker/CROWN -C /home/sebastian/mnt/work/Embedding/Kingmaker_tauID/KingMaker/CROWN/analysis_configurations/tau rev-parse --show-toplevel --abbrev-ref HEAD`
>
> <details><summary>Explored 3 files, a search</summary>
>
> - Read `~/mnt/work/Embedding/Kingmaker_tauID/KingMaker/CROWN/analysis_configurations/tau/variations.py`
> - Read `~/mnt/work/Embedding/Kingmaker_tauID/KingMaker/CROWN/analysis_configurations/tau/variations.py`
> - Searched for `configuration\.|add_shift|defaults` in `variations.py`
> - Read `~/mnt/work/Embedding/Kingmaker_tauID/KingMaker/CROWN/analysis_configurations/tau/config_run3_v15_tau_embedding_tauid_es_sf.py`
>
> </details>
>
> - Ran `git -c safe.directory=/home/sebastian/mnt/work/Embedding/Kingmaker_tauID/KingMaker/CROWN/analysis_configurations/tau -C /home/sebastian/mnt/work/Embedding/Kingmaker_tauID/KingMaker/CROWN/analysis_configurations/tau rev-parse --show-toplevel --abbrev-ref HEAD
> git -c safe.directory=/home/sebastian/mnt/work/Embedding/Kingmaker_tauID/KingMaker/CROWN/analysis_configurations/tau -C /home/sebastian/mnt/work/Embedding/Kingmaker_tauID/KingMaker/CROWN/analysis_configurations/tau log -1 --format='%H%n%ad%n%s' --date=iso-strict
> git -c safe.directory=/home/sebastian/mnt/work/Embedding/Kingmaker_tauID/KingMaker/CROWN/analysis_configurations/tau -C /home/sebastian/mnt/work/Embedding/Kingmaker_tauID/KingMaker/CROWN/analysis_configurations/tau status --short --untracked-files=no -- variations.py config_run3_v15_tau_embedding_tauid_es_sf.py tau_embedding_settings_SFs.py
> git -c safe.directory=/home/sebastian/mnt/work/Embedding/Kingmaker_tauID/KingMaker/CROWN -C /home/sebastian/mnt/work/Embedding/Kingmaker_tauID/KingMaker/CROWN ls-tree HEAD analysis_configurations/tau`
>
> </details>
>
> Die lokale TauAnalysis-Datei ist zugänglich. Sie enthält genau die zuvor auffälligen Namen: MET mit `Up_2024` am Ende und getrennte Myontrigger-Variationen für Stat/Syst. Damit passen diese Unterschiede zu eurem lokalen Produktionscode; ich prüfe noch den Git-Stand und die verwendete Konfiguration.
>
> <details><summary>Explored a file, 2 searches, ran a command</summary>
>
> <details><summary>Explored a file, 2 searches</summary>
>
> - Read `~/mnt/work/Embedding/Kingmaker_tauID/KingMaker/CROWN/analysis_configurations/tau/config_run3_v15_tau_embedding_tauid_es_sf.py`
> - Searched for `add_Variations\(` in `config_run3_v15_tau_embedding_tauid_es_sf.py`
> - Searched for `root_file\.Get|GetListOfLeaves` in `booking.py`
>
> </details>
>
> - Ran `python3 - <<'PY'
> from pathlib import Path
> from collections import Counter
> samples = ['DY','TT','ST','VV','W']
> def keys(sample):
>     result = set()
>     active = False
>     for line in Path(f'smhtt_ul/validation_database/First_try_Run3_2024C/2024_mt_{sample}.yaml').open():
>         if line.rstrip() == 'quantities_per_vars:':
>             active = True
>             continue
>         if active:
>             if line and not line[0].isspace():
>                 break
>             if line.startswith('    ') and not line.startswith('     ') and line.rstrip().endswith(':'):
>                 result.add(line.strip()[:-1])
>     return result
> expected = set()
> def pair(base):
>     expected.update(base + side for side in ['Up','Down'])
> pair('CMS_pileup_2024')
> for base in ['CMS_scale_m_stat_2024','CMS_scale_m_syst','CMS_res_m_stat_2024','CMS_res_m_syst','CMS_eff_m_id_stat_2024','CMS_eff_m_id_syst','CMS_eff_m_iso_stat_2024','CMS_eff_m_iso_syst','CMS_res_e','CMS_scale_e']:
>     pair(base)
> expected.update(f'CMS_scale_met_unclustered_energy{side}_2024' for side in ['Up','Down'])
> for base in ['CMS_res_met_recoil_resolution_2024','CMS_scale_met_recoil_response_2024']:
>     pair(base)
> for dm in [0,1,10,11]:
>     for pt in ['20to40','40to60','60toInf']:
>         pair(f'CMS_scale_t_DM{dm}_genTau_pT{pt}_2024')
>         pair(f'CMS_eff_t_DeepTau2018v2p5_VSjet_DM{dm}_pT{pt}_2024')
>     for region in ['barrel','endcap']:
>         pair(f'CMS_scale_t_DM{dm}_genElectron_{region}_2024')
>         pair(f'CMS_fake_t_DeepTau2018v2p5_VSe_DM{dm}_{region}_2024')
>     pair(f'CMS_scale_t_DM{dm}_genMuon_2024')
> for wheel in range(1,6):
>     pair(f'CMS_fake_t_DeepTau2018v2p5_VSmu_wheel{wheel}_2024')
> pair('CMS_res_j_2024')
> for name in ['Total','Absolute','FlavorQCD','BBEC1','HF','EC2','RelativeBal','Absolute_2024','BBEC1_2024','HF_2024','EC2_2024','RelativeSample_2024']:
>     pair(f'CMS_scale_j_{name}')
> for side in ['UP','DOWN']:
>     expected.add(f'CMS_eff_m_trigger_stat_2024{side}')
>     expected.add(f'CMS_eff_m_trigger_syst{side}')
> print('Aus den lokalen Definitionen zusammengestellte MC-Namen:', len(expected))
> for sample in samples:
>     observed = keys(sample)
>     print(sample, 'Namen:',len(observed), 'uebereinstimmend:',len(observed & expected))
>     print('  Nur im Cache:',sorted(observed - expected))
>     print('  Nur in rekonstruierter Liste:', sorted(expected - observed))
>     assert observed == expected
> print('PASS: Alle 156 Namen stimmen in allen fuenf MC-Metadatenlisten ueberein.')
> PY`
>
> </details>
>
> <details><summary>Explored 2 files, 3 searches, ran 3 commands</summary>
>
> <details><summary>Explored 2 files, a search</summary>
>
> - Read `~/mnt/work/Embedding/Kingmaker_tauID/KingMaker/CROWN/analysis_configurations/tau/variations.py`
> - Read `~/mnt/work/Embedding/Kingmaker_tauID/KingMaker/CROWN/analysis_configurations/tau/tau_embedding_settings_SFs.py`
> - Searched for `measure_tauID|measure_tauES|arange|EMBtauESshift|add_shift` in `tau_embedding_settings_SFs.py`
>
> </details>
>
> - Ran `nl -ba /home/sebastian/mnt/work/Embedding/Kingmaker_tauID/KingMaker/CROWN/analysis_configurations/tau/tau_embedding_settings_SFs.py | sed -n '770,866p'
> nl -ba /home/sebastian/mnt/work/Embedding/Kingmaker_tauID/KingMaker/CROWN/analysis_configurations/tau/variations.py | sed -n '1045,1059p'
> rg -n -m 8 'git|commit|analysis_config|configuration|all_revised_v1' /home/sebastian/mnt/work/Embedding/Kingmaker_tauID/KingMaker/config/*.yaml`
>
> - Ran `python3 - <<'PY'
> import ast
> from pathlib import Path
> local = Path('/home/sebastian/mnt/work/Embedding/Kingmaker_tauID/KingMaker/CROWN/analysis_configurations/tau/variations.py')
> tree=ast.parse(local.read_text())
> expected=set()
> def pair(base):
>     expected.update(base+side for side in ['Up','Down'])
> pair('CMS_pileup_2024')
> for node in ast.walk(tree):
>     if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id=='add_shift' and 123<=node.lineno<=126:
>         name=next(kw.value for kw in node.keywords if kw.arg=='name')
>         pair(eval(compile(ast.Expression(name), '<local_muon_names>', 'eval'), {'__builtins__':{}}, {'shift_era_tag':'2024'}))
> for base in ['CMS_eff_m_id_stat_2024','CMS_eff_m_id_syst','CMS_eff_m_iso_stat_2024','CMS_eff_m_iso_syst','CMS_res_e','CMS_scale_e']:
>     pair(base)
> expected.update(f'CMS_scale_met_unclustered_energy{side}_2024' for side in ['Up','Down'])
> for base in ['CMS_res_met_recoil_resolution_2024','CMS_scale_met_recoil_response_2024']:
>     pair(base)
> for dm in [0,1,10,11]:
>     for pt in ['20to40','40to60','60toInf']:
>         pair(f'CMS_scale_t_DM{dm}_genTau_pT{pt}_2024')
>         pair(f'CMS_eff_t_DeepTau2018v2p5_VSjet_DM{dm}_pT{pt}_2024')
>     for region in ['barrel','endcap']:
>         pair(f'CMS_scale_t_DM{dm}_genElectron_{region}_2024')
>         pair(f'CMS_fake_t_DeepTau2018v2p5_VSe_DM{dm}_{region}_2024')
>     pair(f'CMS_scale_t_DM{dm}_genMuon_2024')
> for wheel in range(1,6):
>     pair(f'CMS_fake_t_DeepTau2018v2p5_VSmu_wheel{wheel}_2024')
> pair('CMS_res_j_2024')
> for name in ['Total','Absolute','FlavorQCD','BBEC1','HF','EC2','RelativeBal','Absolute_2024','BBEC1_2024','HF_2024','EC2_2024','RelativeSample_2024']:
>     pair(f'CMS_scale_j_{name}')
> for side in ['UP','DOWN']:
>     expected.add(f'CMS_eff_m_trigger_stat_2024{side}')
>     expected.add(f'CMS_eff_m_trigger_syst{side}')
>
> def keys(sample):
>     result=set()
>     active=False
>     for line in Path(f'smhtt_ul/validation_database/First_try_Run3_2024C/2024_mt_{sample}.yaml').open():
>         if line.rstrip()=='quantities_per_vars:':
>             active=True
>             continue
>         if active:
>             if line and not line[0].isspace():
>                 break
>             if line.startswith('    ') and not line.startswith('     ') and line.rstrip().endswith(':'):
>                 result.add(line.strip()[:-1])
>     return result
> for sample in ['DY','TT','ST','VV','W']:
>     observed=keys(sample)
>     print(sample, 'erwartet=',len(expected),'Metadaten=',len(observed),'gleichnamig=',len(expected & observed))
>     print('  Nicht zugeordnet:',sorted(observed-expected))
>     print('  Nicht im Cache:',sorted(expected-observed))
>     assert expected==observed
> emb_expected = {f'{base}{side}' for base in ['CMS_eff_m_id_stat_2024','CMS_eff_m_id_syst','CMS_eff_m_iso_stat_2024','CMS_eff_m_iso_syst','singleMuonTriggerSF'] for side in ['Up','Down']}
> emb_expected.update(f'EMBtauESshift_{str(round(tenth/10,1)).replace("-","minus").replace(".","p")}' for tenth in range(-200,201) if tenth)
> emb=keys('EMB')
> print('EMB erwartet=',len(emb_expected),'Metadaten=',len(emb),'gleichnamig=',len(emb_expected & emb))
> print('  Nicht zugeordnet:',sorted(emb-emb_expected))
> print('  Nicht im Cache:',sorted(emb_expected-emb))
> assert emb_expected==emb
> print('PASS: Namen aller 156 MC- und 410 EMB-Variationen zugeordnet. Kein ROOT-/CROWN-Lauf ausgefuehrt.')
> PY`
>
> - Ran `git -c safe.directory=/home/sebastian/mnt/work/Embedding/Kingmaker_tauID/KingMaker/CROWN/analysis_configurations/tau -C /home/sebastian/mnt/work/Embedding/Kingmaker_tauID/KingMaker/CROWN/analysis_configurations/tau ls-files --stage -- variations.py config_run3_v15_tau_embedding_tauid_es_sf.py tau_embedding_settings_SFs.py`
>
> <details><summary>Explored 2 searches</summary>
>
> - Searched for `measure_tauES|EMBtauESshift|tauESshift|arange|tau_es_shifts|20\.0|0\.1` in `tau_embedding_settings_SFs.py`
> - Searched for `measure_tauID|TauID|tau_es_producer` in `tau_embedding_settings_SFs.py`
>
> </details>
>
> </details>
>
> Der Namensabgleich passt vollständig: Die lokalen Definitionen erklären alle 156 Variationen in jeder der fünf MC-Metadatenlisten sowie die 410 Embedding-Variationen. Letztere bestehen aus 400 ES-Scanpunkten und zehn Myonkorrektur-Variationen. Die alten Namen werden weiterhin von der SMHTT-Histogrammkonfiguration angefordert; deren Zuordnung müssen wir anpassen.
</details>

**Ja, ich habe eure lokale CROWN-/TauAnalysis-Version gefunden und geprüft. Ihre Variationsnamen passen vollständig zu euren gespeicherten 2024C-Metadaten.**

Die lokalen Git-Stände sind:

- **CROWN:** `run3_tauID_production`, Commit `c139de5`.
- **TauAnalysis:** `SFs_tauID_dev_v15_CW_SK`, Commit `8b265c7`.

Die relevante Datei ist diese lokale [TauAnalysis-variations.py](~/mnt/work/Embedding/Kingmaker_tauID/KingMaker/CROWN/analysis_configurations/tau/variations.py). Die Produktionskonfiguration ruft sie ausdrücklich auf: [config_run3_v15_tau_embedding_tauid_es_sf.py:1048](~/mnt/work/Embedding/Kingmaker_tauID/KingMaker/CROWN/analysis_configurations/tau/config_run3_v15_tau_embedding_tauid_es_sf.py:1048).

**Damit sind insbesondere die Unterschiede zum verlinkten GitHub-Stand erklärt:**

| Thema | Eure lokale Definition |
|---|---|
| MET | `CMS_scale_met_unclustered_energyUp_2024` |
| Trigger, statistisch | `CMS_eff_m_trigger_stat_2024UP` |
| Trigger, systematisch | `CMS_eff_m_trigger_systUP` |
| JES | `REGROUPED = True`, also zusammengefasste Quellen |
| TauID/TauES | Vier DMs und drei \(p_T\)-Bereiche |

Die entsprechenden Definitionen stehen bei [MET:204](~/mnt/work/Embedding/Kingmaker_tauID/KingMaker/CROWN/analysis_configurations/tau/variations.py:204), [Trigger:770](~/mnt/work/Embedding/Kingmaker_tauID/KingMaker/CROWN/analysis_configurations/tau/variations.py:770) und [JES:548](~/mnt/work/Embedding/Kingmaker_tauID/KingMaker/CROWN/analysis_configurations/tau/variations.py:548).

Der vollständige Namensvergleich ergab:

- **DY, TT, ST, VV und W:** jeweils alle **156 Variationsnamen** zugeordnet, keine Namensabweichung.
- **Embedding:** alle **410 Namen** zugeordnet: 400 ES-Scanpunkte plus zehn Myonkorrektur-Variationen.

**Für die Anpassung unserer SMHTT-Konfiguration ist deshalb eure lokale TauAnalysis-Version die passende Namensreferenz.** Die Abweichung besteht weiterhin zwischen dieser Produktion und den alten Eingabenamen in `smhtt_ul/config/shapes/variations.py`.

Die Prüfung bestätigt die Namenszuordnung; welche Quellen der Fit verwenden soll, bleibt eine separate Festlegung. Ich habe keine Dateien verändert.

> macht Sofia das genauso wie wir ?

**Bei der Erzeugung der Variationen in CROWN: grundsätzlich ja.** Sofia und eure lokale Version definieren ausdrücklich:

- welche Unsicherheitsquellen erzeugt werden,
- wie deren Up/Down-Varianten heißen,
- für welche Jahre, Kanäle und Samples sie gelten.

Auch die **2024-Aufteilung von TauID und TauES nach DM und \(p_T\)** findet sich in beiden Versionen.

**Die Umsetzung ist aber nicht vollständig identisch:**

| Beispiel | Sofias verlinkter Stand | Eure lokale Version |
|---|---|---|
| MET-Namen | `…energy_2024Up` | `…energyUp_2024` |
| MC-Myontrigger | Ein Up/Down-Paar | Zwei Paare mit Stat-/Syst-Bezeichnungen |
| TauID/TauES-Producer | Allgemeine Producer | Zusätzliche `_Experimental`-Producer |

Wichtig ist die Trennung der Arbeitsschritte:

```text
CROWN-variations.py
    → erzeugt die verschobenen Branches

SMHTT/config/shapes/variations.py
    → fordert diese Branches für Histogramme an
```

**Euer lokales CROWN folgt also demselben Grundprinzip wie Sofias Code.** Ob Sofia auch denselben TauID-/ES-Fit und dieselbe Auswahl an Fitunsicherheiten verwendet, lässt sich aus ihrer CROWN-Datei allein nicht feststellen.

> Was passiert wenn ich das Skript erstmal nur für nominal ausführe, was muss ich da mchen ? Muss ich dafür was ändern ?

<details><summary>4 previous messages</summary>

> Context compaction
>
> Source: automatic
> Status: completed
>
> Ich schaue im aktuellen Skript nach, wie du nur nominale Histogramme erzeugst und ob dabei der separate TauES-Scan weiterläuft.
>
> <details><summary>Explored 2 files, a search, ran a command</summary>
>
> - Ran `pwd`
>
> <details><summary>Explored 2 files, a search</summary>
>
> - Read `./make_sfs_18.sh`
> - Read `./tau_id_es_measurement/emb_tau_id_sfs_ul.sh`
> - Searched for `skip.systematic|special_analysis|add_tauES|es_up|es_down|tes_precision|book_tauES|apply_tauid` in `produce_shapes_tauid_es.py`
>
> </details>
>
> </details>
>
> <details><summary>Explored 18 files, a search</summary>
>
> - Read `./tau_id_es_measurement/emb_tau_id_sfs_ul.sh`
> - Read `./make_sfs_18.sh`
> - Read `./shapes/produce_shapes_tauid_es.py`
> - Searched for `es_up|es_down|tes_precision|es_family|embminus|emb0p|EMB|processes` in `plot_shapes_control_es_shifts.py`
> - Read `./utils/setup_shapes.sh`
> - Read `./shapes/utils.py`
> - Read `./shapes/produce_shapes_tauid_es.py`
> - Read `./shapes/produce_shapes_tauid_es.py`
> - Read `./shapes/produce_shapes_tauid_es.py`
> - Read `./shapes/do_estimations.py`
> - Read `./shapes/do_estimations.py`
> - Read `./shapes/do_estimations.py`
> - Read `./shapes/estimations/ttbar_emb.py`
> - Read `./plotting/plot_shapes_control_es_shifts.py`
> - Read `./plotting/plot_shapes_control_es_shifts.py`
> - Read `./shapes/utils.py`
> - Read `./shapes/do_estimations.py`
> - Read `./utils/setup_ul_samples.sh`
> - Read `./ntuple_processor/variations.py`
>
> </details>
</details>

**Ja. Für einen ersten Lauf mit nominalen Histogrammen kannst du die Systematiken ausschalten.** Die nominalen Ereignisgewichte bleiben dabei erhalten.

Dafür würde ich diese drei Dinge einstellen:

1. **Die normalen Up/Down-Systematiken ausschalten.** Ergänze im CONTROL-Aufruf in [emb_tau_id_sfs_ul.sh](./smhtt_ul/tau_id_es_measurement/emb_tau_id_sfs_ul.sh:152):

   ```bash
   --special-analysis TauID_ES \
   --skip-systematic-variations \
   --tes_precision "${TES_precision}" \
   --es-up "${ES_up}" --es-down "${ES_down}" \
   --xrootd
   ```

   Dadurch werden die bisher problematischen Run-2-Systematiknamen nicht angefordert.

2. **Auch den separaten TauES-Scan ausschalten**, wenn du wirklich nur den nominalen Energiepunkt möchtest. In [make_sfs_18.sh](./smhtt_ul/make_sfs_18.sh:12) ersetzt du:

   ```bash
   20.0 \
   -20.0 \
   ```

   durch:

   ```bash
   0.0 \
   0.0 \
   ```

   **Der Schalter aus Punkt 1 allein schaltet diesen Scan nicht aus.** Mit beiden Grenzen auf null bleibt nur das nominale Embedding.

3. **Den Hintergrundschätzungsaufruf korrigieren.** Bei dir steht `-s TauID_ES` momentan allein in der nächsten Zeile. Das würde als eigener Shell-Befehl ausgeführt und zum Abbruch führen. Für diesen nominalen Test kannst du [den Aufruf](./smhtt_ul/tau_id_es_measurement/emb_tau_id_sfs_ul.sh:162) so schreiben:

   ```bash
   python shapes/do_estimations.py \
       -e "${ERA}" -i "${shapes_rootfile_ctrl}" \
       --do-qcd -s TauID_ES \
       --tes_precision "${TES_precision}" \
       --es-up "${ES_up}" --es-down "${ES_down}"
   ```

   `--do-emb-tt` ist hier weggelassen, weil es zusätzliche Kontaminations-Up/Down-Histogramme erzeugt.

Dann startest du aus deinem `smhtt_ul`-Ordner:

```bash
sh make_sfs_18.sh CONTROL
```

Du bekommst nominale Daten-, MC- und Embedding-Histogramme sowie die QCD-Schätzung und Kontrollplots. SS- und AntiIso-Histogramme werden weiterhin erzeugt; sie dienen den Hintergrundregionen. Das ist ein erster Kontrolllauf, noch keine vollständige Messung mit systematischen Unsicherheiten.

Ich habe nichts geändert.

> Kann ich es jetzt so ausführen, prüfe

<details><summary>3 previous messages</summary>

> Ich prüfe deine aktuellen Änderungen und schaue, ob im nominalen CONTROL-Aufruf noch etwas den Start oder die anschließenden Schritte blockiert.
>
> <details><summary>Explored 4 files, ran 2 commands</summary>
>
> <details><summary>Explored 4 files</summary>
>
> - Read `./make_sfs_18.sh`
> - Read `./tau_id_es_measurement/emb_tau_id_sfs_ul.sh`
> - Read `./utils/setup_root.sh`
> - Read `./utils/setup_shapes.sh`
>
> </details>
>
> - Ran `pwd
> rg --files -g AGENTS.md -g make_sfs_18.sh -g emb_tau_id_sfs_ul.sh -g setup_shapes.sh -g setup_ul_samples.sh -g setup_root.sh`
>
> - Ran `git -c safe.directory=/home/sebastian/mnt/work/Embedding/SMHTT_UL/smhtt_ul diff --check -- make_sfs_18.sh tau_id_es_measurement/emb_tau_id_sfs_ul.sh
> bash -n make_sfs_18.sh tau_id_es_measurement/emb_tau_id_sfs_ul.sh
> readlink -f /bin/sh`
>
> </details>
>
> <details><summary>Explored 4 files, 2 searches, ran 2 commands</summary>
>
> <details><summary>Explored 5 files, 2 searches</summary>
>
> - Read `./shapes/produce_shapes_tauid_es.py`
> - Read `./config/shapes/tauid_measurement_binning.py`
> - Read `./config/shapes/file_names_2024C.py`
> - Searched for `2024|7.25|apply_wps|use_nlo` in `process_selection.py`
> - Searched for `2024|TauID_ES|trg_|iso_` in `channel_selection.py`
> - Read `./plotting/plot_shapes_control_es_shifts.py`
> - Read `./plotting/plot_shapes_control_es_shifts.py`
>
> </details>
>
> - Ran `git -c safe.directory=/home/sebastian/mnt/work/Embedding/SMHTT_UL/smhtt_ul/ntuple_processor rev-parse HEAD
> rg -n 'class WarnDict|cuts|def dataset_from_crownoutput|validation_dataset_name' ntuple_processor/utils/_booking.py ntuple_processor/booking.py
> rg -n 'emb0p2|embminus20p0|es_up|es_down|arange|EMB' Dumbledraw/Dumbledraw/rootfile_parser_inputshapes.py
> sed -n '1,45p' config/gof_binning/binning_2024_mt_First_try_Run3_2024C.yaml`
>
> - Ran `python3 - <<'PY'
> import argparse, ast, sys
> from pathlib import Path
> p = Path('shapes/do_estimations.py')
> t = ast.parse(p.read_text())
> f = next(n for n in t.body if isinstance(n, ast.FunctionDef) and n.name == 'parse_args')
> ns = {'argparse': argparse}
> exec(compile(ast.fix_missing_locations(ast.Module(body=[f], type_ignores=[])), str(p), 'exec'), ns)
> sys.argv = ['do_estimations.py', '-e', '2024', '-i', '/tmp/not-opened.root', '--do-qcd', '--do-emb-tt', '--tes_precision', '0.1', '--es-up', '20.0', '--es-down', '-20.0', '--s', 'TauID_ES']
> a=ns['parse_args']()
> print('Estimator-Argumente akzeptiert:', a)
> for path in ['shapes/produce_shapes_tauid_es.py','shapes/utils.py','shapes/do_estimations.py','plotting/plot_shapes_control_es_shifts.py','config/shapes/process_selection.py','config/shapes/channel_selection.py','config/shapes/tauid_measurement_binning.py']:
>     compile(Path(path).read_text(), path, 'exec')
> print('Syntax der sieben Python-Dateien: OK')
> print('ROOT-Modul verfügbar:', __import__('importlib.util',fromlist=['find_spec']).find_spec('ROOT') is not None)
> PY`
>
> </details>
</details>

**Ja, der CONTROL-Aufruf ist jetzt korrekt für einen Lauf ohne die üblichen Systematikvariationen.** Ich habe keinen weiteren konkreten Blocker im geprüften Code gefunden.

Zwei Einstellungen bedeuten aber, dass es **noch kein rein nominaler Lauf** ist:

- In [make_sfs_18.sh:12](./smhtt_ul/make_sfs_18.sh:12) stehen weiterhin `20.0` und `-20.0`. Damit werden **400 zusätzliche TauES-Punkte** erzeugt. Für ausschließlich nominal beide Werte auf `0.0` setzen.
- In [emb_tau_id_sfs_ul.sh:163](./smhtt_ul/tau_id_es_measurement/emb_tau_id_sfs_ul.sh:163) erzeugt `--do-emb-tt` weiterhin Kontaminations-Up/Down-Histogramme. Für den rein nominalen Test kannst du diesen Schalter entfernen.

`--s TauID_ES` wird tatsächlich akzeptiert; klarer wäre die dokumentierte Schreibweise **`-s TauID_ES`**. Der vorherige Zeilenumbruchfehler ist behoben.

Start aus deinem `smhtt_ul`-Ordner:

```bash
sh make_sfs_18.sh CONTROL
```

Die Syntaxprüfungen bestehen. Einen vollständigen Lauf konnte ich hier mangels ROOT nicht durchführen. Ich habe nichts geändert.

> erkläre mir physikalisch was beide Sachen machen

<details><summary>2 previous messages</summary>

> Ich erkläre dir den TauES-Scan und die Top-Paar-Kontamination getrennt. Dafür prüfe ich kurz, wie der Code die beiden Effekte berechnet.
>
> <details><summary>Explored 4 files, searched the web</summary>
>
> <details><summary>Explored 4 files</summary>
>
> - Read `./shapes/do_estimations.py`
> - Read `./shapes/estimations/ttbar_emb.py`
> - Read `./shapes/produce_shapes_tauid_es.py`
> - Read `./config/shapes/process_selection.py`
>
> </details>
>
> Searched the web for `site.cms.cern.ch tau embedding ttbar contamination energy scale 2019 embedding technique ...`
>
> </details>
</details>

Die beiden Einstellungen behandeln **zwei verschiedene physikalische Effekte**.

**1. Der TauES-Scan: Wie gut stimmt die rekonstruierte Tau-Energie?**

Ein hadronisch zerfallendes Tau hinterlässt sichtbare Zerfallsprodukte im Detektor. Deren rekonstruierte Energie kann im Embedding etwas anders kalibriert sein als in den Daten.

Deshalb erzeugst du Histogramme für verschiedene zusätzliche Energieverschiebungen. Beispielsweise wird bei **+1 %** aus einem Tau-Kandidaten mit \(p_T=40\) GeV ein Kandidat mit ungefähr \(40{,}4\) GeV.

Dadurch ändern sich:

- die sichtbare Masse `m_vis` aus Myon und Tau,
- die Anzahl der Ereignisse, die eine Auswahl bestehen,
- die Zuordnung zu den Tau-\(p_T\)-Kategorien.

Der spätere Fit kann diese Histogramme mit den Daten vergleichen und bestimmen, welche Energieskala am besten passt. Das ist auch für TauID wichtig: Eine verschobene Energie kann die Ereigniszahl verändern und dadurch wie eine andere Identifikationseffizienz aussehen.

Deine **−20 % bis +20 % sind der Suchbereich des Scans**, keine Aussage, dass die Unsicherheit tatsächlich 20 % beträgt.

Mit beiden Grenzen auf `0.0` verwendest du ausschließlich die nominale Energie. Bereits enthaltene Kalibrierungen bleiben erhalten; eine Energieskala kannst du aus diesem einzelnen Punkt noch nicht bestimmen.

**2. `--do-emb-tt`: Unsicherheit durch Top-Paar-Ereignisse im Embedding**

Das Ausgangssample für Embedding enthält überwiegend die gewünschten Z-Ereignisse. Es können aber auch Myonpaare aus anderen Prozessen hineingelangen, beispielsweise aus \(t\bar t\)-Ereignissen. Nach dem Embedding sind diese Beiträge weiterhin enthalten. [CMS beschreibt diese Nicht-Z-Beiträge ausdrücklich.](https://cms-results.web.cern.ch/cms-results/public-results/publications/TAU-18-001/index.html)

Dein Code modelliert eine Unsicherheit darauf mithilfe des simulierten Top-Paar-Beitrags mit echten Taus, genannt `TTT`. In [ttbar_emb.py](./smhtt_ul/shapes/estimations/ttbar_emb.py:71) entstehen:

\[
H_\text{Up}=H_\text{EMB}+0{,}1\,H_\text{TTT},
\qquad
H_\text{Down}=H_\text{EMB}-0{,}1\,H_\text{TTT}.
\]

Ein Beispiel für einen Histogramm-Bin:

- Nominales Embedding: **100 Ereignisse**
- Simulierter `TTT`-Beitrag: **20 Ereignisse**
- Daraus entstehen **102** beziehungsweise **98 Ereignisse**.

Die 10 % beziehen sich also auf **TTT**, nicht auf das gesamte Embedding. Der Faktor ist im Code vorgegeben; die Funktion selbst begründet seine Größe nicht.

Das nominale Embedding bleibt dabei unverändert. Wenn du `--do-emb-tt` entfernst, entfallen lediglich diese zusätzlichen Unsicherheitshistogramme — der enthaltene Top-Beitrag wird dadurch nicht entfernt.

> bist du sicher, dass `--do-emb-tt` entfernen wirklich nur unsicherheiten entfernt ?

<details><summary>3 previous messages</summary>

> Ich prüfe, ob `--do-emb-tt` das nominale Histogramm verändert oder ob spätere Schritte die zusätzlich erzeugten Histogramme benötigen.
>
> <details><summary>Explored 5 files, 2 searches</summary>
>
> - Read `./tau_id_es_measurement/emb_tau_id_sfs_ul.sh`
> - Read `./plotting/plot_shapes_control_es_shifts.py`
> - Read `./shapes/estimations/qcd.py`
> - Searched for `ttbar_contamination|shape_type|Nominal|ttbar` in `rootfile_parser_ntuple_processor_inputshapes.py`
> - Read `./shapes/estimations/ttbar_emb.py`
> - Read `./shapes/do_estimations.py`
> - Searched for `do.emb.tt|CMS_emb_ttbar_contamination|emb_ttbar_contamination_estimation|emb_ttbar` in `shapes`
>
> </details>
>
> <details><summary>Ran a command</summary>
>
> - Ran `python3 - <<'PY'
> import ast, copy, logging, runpy
> from pathlib import Path
> path = Path('shapes/estimations/ttbar_emb.py')
> tree = ast.parse(path.read_text())
> function = next(n for n in tree.body if isinstance(n, ast.FunctionDef))
> maps = runpy.run_path('shapes/estimations/defaults.py')
> ns = {'logger': logging.getLogger('isolated_check'), **{k: maps[k] for k in ('_name_string', '_process_map', '_dataset_map')}}
> exec(compile(ast.fix_missing_locations(ast.Module(body=[function], type_ignores=[])), str(path), 'exec'), ns)
> class TestHistogram:
>     def __init__(self, name, values): self.name, self.values = name, list(values)
>     def Clone(self): return copy.deepcopy(self)
>     def Add(self, other, scale): self.values = [x + scale*y for x,y in zip(self.values,other.values)]
>     def GetName(self): return self.name
>     def SetName(self, name): self.name = name
>     def SetTitle(self, title): self.title = title
> class TestFile:
>     def __init__(self): self.objects = {}
>     def Get(self, name): return self.objects[name]
> file = TestFile()
> for embname in ('EMB', 'emb0p2'):
>     def histogram_key(dataset, process):
>         return ns['_name_string'].format(dataset=dataset, channel='mt', process='-'+process, selection='-DM0', variation='Nominal', variable='m_vis')
>     emb_key = histogram_key('EMB' if embname=='EMB' else embname, ns['_process_map']['EMB'])
>     tt_key = histogram_key(ns['_dataset_map']['TTT'],ns['_process_map']['TTT'])
>     original = TestHistogram(emb_key, [100,200])
>     file.objects[emb_key] = original
>     file.objects[tt_key] = TestHistogram(tt_key,[20,10])
>     before = [(h.name,list(h.values)) for h in file.objects.values()]
>     down = ns[function.name](file,'mt','DM0','m_vis',sub_scale=0.1,embname=embname)
>     up = ns[function.name](file,'mt','DM0','m_vis',sub_scale=-0.1,embname=embname)
>     assert before == [(h.name,list(h.values)) for h in file.objects.values()]
>     assert down.values == [98,199] and up.values == [102,201]
>     assert down.name.replace('CMS_emb_ttbar_contamination_EraDown','Nominal') == emb_key
>     assert up.name.replace('CMS_emb_ttbar_contamination_EraUp','Nominal') == emb_key
>     assert down is not original and up is not original
>     print(embname+': Original unverändert; getrennte Kopien Down='+str(down.values)+', Up='+str(up.values))
> print('Echte Funktion isoliert geprüft, mit Testhistogrammen; kein ROOT-Dateilauf.')
> PY`
>
> </details>
</details>

**Ja, für deinen aktuellen CONTROL-Ablauf ist das bestätigt.** Präziser gesagt: Ohne `--do-emb-tt` werden die zusätzlichen Unsicherheitshistogramme nicht erzeugt. Eine zentrale Korrektur wird dadurch nicht abgeschaltet.

Das sieht man direkt im Code:

1. In [ttbar_emb.py:25](./smhtt_ul/shapes/estimations/ttbar_emb.py:25) wird das nominale Embedding mit **`.Clone()` kopiert**.
2. Auf dieser Kopie wird `±0.1 × TTT` addiert.
3. Die Kopie bekommt anschließend den Namen `CMS_emb_ttbar_contamination_EraUp` beziehungsweise `Down`. **Das ursprüngliche `Nominal` bleibt erhalten.**

Ich habe die tatsächliche Funktion zusätzlich isoliert mit Testhistogrammen ausgeführt: Aus nominal **100** und TTT **20** entstehen **98 und 102**, während das Original weiterhin **100** enthält.

Auch die QCD-Schätzung hängt nicht an diesem Schalter. Deine [Kontrollplots lesen ausdrücklich `Nominal`](./smhtt_ul/plotting/plot_shapes_control_es_shifts.py:319).

**Für nominale Kontrollplots kannst du ihn deshalb weglassen.** Für den späteren Fit müssen diese zusätzlichen Histogramme wieder erzeugt werden, falls die Datacard diese Unsicherheit verwendet. Meine Aussage bedeutet also nicht, dass man sie für die endgültige Messung bedenkenlos dauerhaft streichen kann.

> wo Auf dieser Kopie wird `±0.1 × TTT` addiert.

Genau bei **`base_hist.Add(...)`** in [ttbar_emb.py:71](./smhtt_ul/shapes/estimations/ttbar_emb.py:71):

```python
base_hist.Add(
    rootfile.Get(
        # ... Name des TTT-Histogramms ...
    ),
    -sub_scale,
)
```

Bei ROOT bedeutet `A.Add(B, faktor)`:

```text
A = A + faktor × B
```

Hier ist `A` die Embedding-Kopie und `B` das TTT-Histogramm. Dass TTT verwendet wird, steht oben:

```python
procs_to_subtract = ["TTT"]
```

Der Aufrufer in [do_estimations.py:442](./smhtt_ul/shapes/do_estimations.py:442) führt die Funktion zweimal aus:

| Übergabe | Wegen `-sub_scale` passiert |
|---|---|
| `sub_scale=0.1` | `EMB − 0.1 × TTT` → Down |
| `sub_scale=-0.1` | `EMB + 0.1 × TTT` → Up |

**Das Minus vor `sub_scale` dreht also das übergebene Vorzeichen um.**

> nur wenn do-emb-tt ? : In [ttbar_emb.py (line 25)](./smhtt_ul/shapes/estimations/ttbar_emb.py:25) wird das nominale Embedding mit **`.Clone()` kopiert**.

**Ja, in deinem Ablauf wird diese Kopie nur mit `--do-emb-tt` erzeugt.**

Der Funktionsaufruf steht innerhalb dieser Bedingung in [do_estimations.py:409](./smhtt_ul/shapes/do_estimations.py:409):

```python
if args.do_emb_tt:
    # ...
    estimated_hist = emb_ttbar_contamination_estimation(...)
```

- **Mit `--do-emb-tt`:** Die Funktion läuft, kopiert das nominale Embedding und erzeugt daraus die Up/Down-Histogramme.
- **Ohne `--do-emb-tt`:** Dieser gesamte Block wird übersprungen; auch das `.Clone()` in `ttbar_emb.py` wird nicht ausgeführt.

Das **nominale Embedding-Histogramm existiert bereits vorher** aus der Shape-Produktion. Es wird unabhängig von diesem Schalter erzeugt.

> Sinjd für Control die Working Points relevant aus der .sh

<details><summary>2 previous messages</summary>

> Ich schaue kurz nach, welche Working-Point-Angaben der CONTROL-Schritt tatsächlich verwendet.
>
> <details><summary>Explored 4 files, a search</summary>
>
> - Read `./shapes/produce_shapes_tauid_es.py`
> - Searched for `WP_list|WP_VSe_list|TUPLE_list|vs_jet_wp|vs_ele_wp|vs_mu_wp|apply_wps` in `emb_tau_id_sfs_ul.sh`
> - Read `./make_sfs_18.sh`
> - Read `./tau_id_es_measurement/emb_tau_id_sfs_ul.sh`
> - Read `./config/shapes/channel_selection.py`
>
> </details>
</details>

**Ja, die drei Working Points oben in [make_sfs_18.sh:9](./smhtt_ul/make_sfs_18.sh:9) bestimmen auch bei CONTROL deine Tau-Auswahl:**

```bash
Tight \
VVLoose \
Tight \
```

| Angabe | Bedeutung |
|---|---|
| Erstes `Tight` | Tau-ID gegen Jets |
| `VVLoose` | Tau-ID gegen Elektronen |
| Zweites `Tight` | Tau-ID gegen Myonen |

Der CONTROL-Aufruf gibt sie an den Histogramm-Produzenten weiter. In [channel_selection.py:290](./smhtt_ul/config/shapes/channel_selection.py:290) entstehen daraus diese Bedingungen:

```python
id_tau_vsJet_Tight_2 > 0.5
id_tau_vsEle_VVLoose_2 > 0.5
id_tau_vsMu_Tight_VVLoose_2 > 0.5
```

**Ein Tau-Kandidat muss alle drei Bedingungen erfüllen**, um in die normale ausgewählte Region zu gelangen. Änderst du einen WP, können sich Ereigniszahl und Histogrammform ändern. Das gilt auch beim nominalen Lauf.

Die Listen **ganz unten**:

```bash
Medium,Tight \
VVLoose,Tight
```

werden im CONTROL-Schritt dagegen nicht verwendet. Sie gehören zur späteren Erstellung der Korrekturdateien.

Auch das ausgeschaltete `--apply-tauid` deaktiviert diese Auswahl nicht: Es steuert den zusätzlichen TauID-Korrekturfaktor auf dem Embedding.

> schreibe mir für controll, XSEC, binning jeweils ein eiogenes Shell Skript was den jeweilige Block in emb_tau_id_sfs_ul.sh ausführt

<details><summary>4 previous messages</summary>

> Ich erstelle drei Startskripte für `CONTROL`, `XSEC` und `BINNING`, die jeweils den bestehenden Block in `emb_tau_id_sfs_ul.sh` aufrufen. Dafür übernehme ich deine aktuellen Einstellungen und prüfe die Argumentübergabe, ohne die Analyse zu starten.
>
> <details><summary>Explored 4 files, 2 lists, ran 2 commands</summary>
>
> <details><summary>Explored 4 files, 2 lists</summary>
>
> - Read `./make_sfs_18.sh`
> - Read `./tau_id_es_measurement/emb_tau_id_sfs_ul.sh`
> - Read `./utils/setup_ul_samples.sh`
> - Read `./utils/setup_root.sh`
> - Listed files in `.`
> - Listed files in `make_sfs_18.sh`
>
> </details>
>
> - Ran `pwd
> rg --files -g AGENTS.md -g '*control*.sh' -g '*binning*.sh' -g '*xsec*.sh' -g 'make_sfs*.sh' -g '.gitignore'`
>
> - Ran `git -c safe.directory=/home/sebastian/mnt/work/Embedding/SMHTT_UL/smhtt_ul status --short --untracked-files=normal -- make_sfs_18.sh tau_id_es_measurement/emb_tau_id_sfs_ul.sh AGENTS.md
> command -v shellcheck`
>
> </details>
>
> Die drei Starter rufen das Hauptskript direkt mit dem jeweiligen Modus auf. Sie übernehmen 2024C, `all_revised_v1`, Tight/VVLoose/Tight und die ES-Grenzen `0.0/0.0`. Du kannst sie mit `sh` starten; intern verwenden sie Bash, weil das Hauptskript Bash-Syntax benötigt.
>
> <details><summary>Created 3 files, ran 2 commands</summary>
>
> - Wrote `./smhtt_ul/run_binning.sh` (+34 -0)
> - Wrote `./smhtt_ul/run_control.sh` (+39 -0)
> - Wrote `./smhtt_ul/run_xsec.sh` (+30 -0)
> - Ran `sh -n run_control.sh run_xsec.sh run_binning.sh
> bash -n run_control.sh run_xsec.sh run_binning.sh
> python3 - <<'PY'
> import os, shlex, subprocess, tempfile
> from pathlib import Path
> repo=Path.cwd()
> source=(repo/'make_sfs_18.sh').read_text().replace('\\\n',' ')
> tokens=shlex.split(source,comments=True)
> start=tokens.index('tau_id_es_measurement/emb_tau_id_sfs_ul.sh')
> expected=tokens[start+1:start+15]
> assert len(expected)==14
> with tempfile.TemporaryDirectory(prefix='tauid starter check ') as directory:
>     temporary=Path(directory)
>     mock=temporary/'bash'
>     mock.write_text('#!/bin/sh\nprintf \'%s\\0\' "$PWD" "$@" > "$CAPTURE_PATH"\n')
>     mock.chmod(0o700)
>     for script,mode in [('run_control.sh','CONTROL'),('run_xsec.sh','XSEC'),('run_binning.sh','BINNING')]:
>         capture=temporary/(mode+'.args')
>         env={**os.environ,'PATH':str(temporary)+os.pathsep+os.environ['PATH'],'CAPTURE_PATH':str(capture)}
>         subprocess.run(['/bin/sh',str(repo/script)],cwd=temporary,env=env,check=True,capture_output=True,text=True)
>         values=capture.read_bytes().split(b'\0')[:-1]
>         values=[value.decode() for value in values]
>         wanted=expected.copy()
>         wanted[4]=mode
>         assert values[0]==str(repo),values[0]
>         assert values[1]=='tau_id_es_measurement/emb_tau_id_sfs_ul.sh',values[1]
>         assert values[2:]==wanted,(script,values[2:],wanted)
>         print(script+': korrekter Modus '+mode+', alle 14 Argumente passen zu make_sfs_18.sh; Start aus anderem Arbeitsverzeichnis OK.')
> for filename in ('run_control.sh','run_xsec.sh','run_binning.sh'):
>     text=(repo/filename).read_text()
>     assert text.endswith('\n')
>     assert all(line.rstrip()==line for line in text.splitlines())
> print('sh-/Bash-Syntax und Leerzeichen geprueft. Alle Hauptskript-Aufrufe wurden abgefangen; keine Analyse ausgefuehrt.')
> PY`
> - Ran `git -c safe.directory=/home/sebastian/mnt/work/Embedding/SMHTT_UL/smhtt_ul diff --check -- make_sfs_18.sh tau_id_es_measurement/emb_tau_id_sfs_ul.sh run_control.sh run_xsec.sh run_binning.sh
> git -c safe.directory=/home/sebastian/mnt/work/Embedding/SMHTT_UL/smhtt_ul status --short --untracked-files=normal -- make_sfs_18.sh tau_id_es_measurement/emb_tau_id_sfs_ul.sh run_control.sh run_xsec.sh run_binning.sh
> nl -ba run_control.sh
> nl -ba run_xsec.sh
> nl -ba run_binning.sh`
>
> </details>
</details>

Die drei Startskripte sind erstellt:

- [run_xsec.sh](./smhtt_ul/run_xsec.sh): `sh run_xsec.sh`
- [run_binning.sh](./smhtt_ul/run_binning.sh): `sh run_binning.sh`
- [run_control.sh](./smhtt_ul/run_control.sh): `sh run_control.sh`

Jedes ruft den entsprechenden bestehenden Block in `emb_tau_id_sfs_ul.sh` auf. Deine aktuellen Einstellungen sind übernommen; CONTROL verwendet ES `0.0/0.0`.

**Einstellungen wie Working Points änderst du jetzt im jeweiligen neuen Starter.** Die Analysebefehle bleiben im Hauptskript.

Syntax und Argumentübergabe sind geprüft. Die Analyse wurde nicht gestartet.

> wie prüfe ich ob xsec die crosssection geschrieben hat im dCache

<details><summary>2 previous messages</summary>

> Ich prüfe im XSEC-Produzenten, wo er die Friend-Dateien ablegt und wie der gespeicherte Crosssection-Wert heißt. Dann gebe ich dir die Befehle zum Nachsehen.
>
> <details><summary>Explored 3 files, 2 searches, a list</summary>
>
> - Read `./friends/build_friend_tree.py`
> - Searched for `xsec|cross|TFile|Snapshot|outputpath|output_path|output_file|weight|tree|Write|mkdir|exists|gfal|xrdfs` in `build_friend_tree.py`
> - Read `./run_xsec.sh`
> - Read `./utils/setup_ul_samples.sh`
> - Listed files in `friends`
> - Searched for `crossSection|cross_section|xsec|numberGeneratedEvents|sumWeights|genWeight` in `friends`
>
> </details>
</details>

**Prüfe zuerst, ob Dateien vorhanden sind, und danach ihren Inhalt.** Der XSEC-Schritt schreibt separate ROOT-Friend-Dateien.

1. **Auf dCache nachsehen:**

   ```bash
   XSEC_BASE="root://cmsdcache-kit-disk.gridka.de//store/user/skaiser/CROWN/ntuples/tauid_2024C_mt_all_revised_v1/CROWNFriends/xsec/2024"

   gfal-ls "$XSEC_BASE"
   ```

   Dort sollten MC-Sampleordner stehen. Wähle einen und liste seine Dateien auf:

   ```bash
   gfal-ls "$XSEC_BASE/SAMPLENICK/mt/"
   ```

   `SAMPLENICK` durch einen tatsächlich angezeigten Ordnernamen ersetzen.

2. **Eine Friend-Datei mit ROOT öffnen**, aus deinem `smhtt_ul`-Ordner:

   ```bash
   source utils/setup_root.sh
   root -l "$XSEC_BASE/SAMPLENICK/mt/DATEINAME.root"
   ```

   Auch `DATEINAME.root` durch einen angezeigten Dateinamen ersetzen.

3. **Im ROOT-Prompt den Inhalt prüfen:**

   ```cpp
   auto tree = (TTree*)_file0->Get("ntuple");
   tree->GetEntries();
   tree->Scan("crossSectionPerEventWeight:numberGeneratedEventsWeight:negative_events_fraction", "", "", 5);
   ```

   Die letzte Zeile zeigt die Werte der ersten fünf Ereignisse. **`crossSectionPerEventWeight` enthält die Crosssection aus `datasets.json`**, wie in [build_friend_tree.py:155](./smhtt_ul/friends/build_friend_tree.py:155) festgelegt.

   Mit `.q` verlässt du ROOT.

Bei einer nicht leeren Eingabedatei sollten diese drei Spalten vorhanden sein und die Ereigniszahl des Friends zur ursprünglichen Ntuple-Datei passen. **Für Daten und Embedding werden keine XSEC-Friends erzeugt.**

> warum ist das nur für mc

**Weil MC-Ereignisse erst auf die erwartete Ereigniszahl in deinen Daten skaliert werden müssen.**

- **MC:** Man erzeugt eine gewählte Anzahl simulierter Ereignisse. Eine Million simulierte Top-Ereignisse bedeutet nicht, dass genauso viele in deinen Daten vorkommen. Dafür brauchst du den Wirkungsquerschnitt \(\sigma\) und deine Luminosität \(L\):

  \[
  N_{\text{erwartet}}=\sigma\cdot L
  \]

  Vereinfacht bekommt jedes MC-Ereignis deshalb das Gewicht \(\sigma L/N_{\text{generiert}}\). Weitere Korrekturen, etwa für Generatorgewichte und Selektion, kommen hinzu. Die XSEC-Friends liefern die dafür benötigten Zahlen.

- **Daten:** Das sind bereits tatsächlich aufgezeichnete Ereignisse. Ihre Häufigkeit muss nicht aus einem simulierten Wirkungsquerschnitt berechnet werden.

- **Embedding:** Obwohl Tau-Zerfälle simuliert werden, stammt das Ausgangssample aus aufgezeichneten Myon-Ereignissen. Seine Normierung basiert auf diesem Datensample und speziellen Embedding-Korrekturen. Deshalb behandelt dein Code es nicht wie ein vollständig simuliertes MC-Sample und erzeugt dafür keine XSEC-Friends.

**Embedding benötigt also durchaus Gewichte — aber diese MC-Normierung über eine Sample-Crosssection gehört in deinem Ablauf nicht dazu.**

> (KingMaker) bash-5.1$ cd SMHTT_UL/smhtt_ul/
> (KingMaker) bash-5.1$ source utils/setup_root.sh
> [INFO] Trying to source LCG stack: /cvmfs/sft.cern.ch/lcg/views/LCG_108/x86_64-el9-gcc15-opt/setup.sh
> [INFO] Successfully sourced LCG stack.
> (KingMaker) bash-5.1$ root -l "$XSEC_BASE/TBbarQtoLNu-t-channel-4FS_TuneCP5_13p6TeV_powheg-madspin-pythia8_RunIII2024Summer24NanoAODv15-150X_mcRun3_2024_realistic_v2-v2/mt/TBbarQtoLNu-t-channel-4FS_TuneCP5_13p6TeV_powheg-madspin-pythia8_RunIII2024Summer24NanoAODv15-150X_mcRun3_2024_realistic_v2-v2_9.root
> "
> Error in <TApplication::GetOptions>: macro root://cmsdcache-kit-disk.gridka.de//store/user/skaiser/CROWN/ntuples/tauid_2024C_mt_all_revised_v1/CROWNFriends/xsec/2024/TBbarQtoLNu-t-channel-4FS_TuneCP5_13p6TeV_powheg-madspin-pythia8_RunIII2024Summer24NanoAODv15-150X_mcRun3_2024_realistic_v2-v2/mt/TBbarQtoLNu-t-channel-4FS_TuneCP5_13p6TeV_powheg-madspin-pythia8_RunIII2024Summer24NanoAODv15-150X_mcRun3_2024_realistic_v2-v2_9.root
>  not found
> (KingMaker) bash-5.1$ XSEC_BASE="root://cmsdcache-kit-disk.gridka.de//store/user/skaiser/CROWN/ntuples/tauid_2024C_mt_all_revised_v1/CROWNFriends/xsec/2024"
>
> gfal-ls "$XSEC_BASE"
> Python path configuration:
>   PYTHONHOME = '/cvmfs/sft.cern.ch/lcg/releases/Python/3.12.11-531c6/x86_64-el9-gcc15-opt'
>   PYTHONPATH = '/work/skaiser/Embedding/SMHTT_UL/smhtt_ul:/cvmfs/sft.cern.ch/lcg/views/LCG_108/x86_64-el9-gcc15-opt/lib/python3.12/site-packages/itk:/cvmfs/sft.cern.ch/lcg/views/LCG_108/x86_64-el9-gcc15-opt/python:/cvmfs/sft.cern.ch/lcg/views/LCG_108/x86_64-el9-gcc15-opt/lib:/cvmfs/sft.cern.ch/lcg/views/LCG_108/x86_64-el9-gcc15-opt/lib/python3.12/site-packages:/work/skaiser/Embedding/Kingmaker_tauID/KingMaker/./processor/tasks:/work/skaiser/Embedding/Kingmaker_tauID/KingMaker/./processor:/work/skaiser/Embedding/Kingmaker_tauID/KingMaker/./law:'
>   program name = '/usr/bin/python'
>   isolated = 0
>   environment = 1
>   user site = 1
>   import site = 1
>   sys._base_executable = '/usr/bin/python'
>   sys.base_prefix = '/cvmfs/sft.cern.ch/lcg/releases/Python/3.12.11-531c6/x86_64-el9-gcc15-opt'
>   sys.base_exec_prefix = '/cvmfs/sft.cern.ch/lcg/releases/Python/3.12.11-531c6/x86_64-el9-gcc15-opt'
>   sys.platlibdir = 'lib64'
>   sys.executable = '/usr/bin/python'
>   sys.prefix = '/cvmfs/sft.cern.ch/lcg/releases/Python/3.12.11-531c6/x86_64-el9-gcc15-opt'
>   sys.exec_prefix = '/cvmfs/sft.cern.ch/lcg/releases/Python/3.12.11-531c6/x86_64-el9-gcc15-opt'
>   sys.path = [
>     '/work/skaiser/Embedding/SMHTT_UL/smhtt_ul',
>     '/cvmfs/sft.cern.ch/lcg/views/LCG_108/x86_64-el9-gcc15-opt/lib/python3.12/site-packages/itk',
>     '/cvmfs/sft.cern.ch/lcg/views/LCG_108/x86_64-el9-gcc15-opt/python',
>     '/cvmfs/sft.cern.ch/lcg/views/LCG_108/x86_64-el9-gcc15-opt/lib',
>     '/cvmfs/sft.cern.ch/lcg/views/LCG_108/x86_64-el9-gcc15-opt/lib/python3.12/site-packages',
>     '/work/skaiser/Embedding/Kingmaker_tauID/KingMaker/./processor/tasks',
>     '/work/skaiser/Embedding/Kingmaker_tauID/KingMaker/./processor',
>     '/work/skaiser/Embedding/Kingmaker_tauID/KingMaker/./law',
>     '',
>     '/cvmfs/sft.cern.ch/lcg/releases/Python/3.12.11-531c6/x86_64-el9-gcc15-opt/lib64/python39.zip',
>     '/cvmfs/sft.cern.ch/lcg/releases/Python/3.12.11-531c6/x86_64-el9-gcc15-opt/lib64/python3.9',
>     '/cvmfs/sft.cern.ch/lcg/releases/Python/3.12.11-531c6/x86_64-el9-gcc15-opt/lib64/python3.9/lib-dynload',
>   ]
> Fatal Python error: init_fs_encoding: failed to get the Python codec of the filesystem encoding
> Python runtime state: core initialized
> ModuleNotFoundError: No module named 'encodings'
>
> Current thread 0x00007fbe12fcf740 (most recent call first):
> <no Python frame>
> (KingMaker) bash-5.1$

<details><summary>2 previous messages</summary>

> Im ROOT-Aufruf steht ein Zeilenumbruch innerhalb des Dateinamens. Der `gfal-ls`-Fehler deutet außerdem auf einen Konflikt zwischen System-Python und der geladenen LCG-Umgebung hin. Ich prüfe die passende Korrektur für beide Aufrufe.
>
> <details><summary>Ran a command, searched the web</summary>
>
> - Ran `nl -ba utils/setup_root.sh | sed -n '11,40p'
> command -v gfal-ls
> command -v root
> rg -n 'PYTHONHOME|env -u|gfal-ls|GetOptions|TFile.Open' utils friends/build_friend_tree.py run_xsec.sh`
>
> Searched the web for `site.docs.python.org PYTHONHOME standard Python libraries prefix environment variable ...`
>
> </details>
</details>

Das sind **zwei getrennte Aufruffehler**. Sie zeigen noch nicht, dass die Datei auf dCache fehlt:

- Beim ROOT-Aufruf stand das abschließende `"` erst auf der nächsten Zeile. Dadurch enthält der Dateiname einen **Zeilenumbruch**.
- `gfal-ls` verwendet System-Python, bekommt aber über `PYTHONHOME` die Python-3.12-Umgebung von LCG vorgegeben. Dadurch findet es seine Standardbibliothek nicht. [Python-Dokumentation](https://docs.python.org/3/using/cmdline.html#envvar-PYTHONHOME)

Führe diese Zuweisungen aus — jeweils mit dem abschließenden Anführungszeichen auf derselben Zeile:

```bash
XSEC_BASE="root://cmsdcache-kit-disk.gridka.de//store/user/skaiser/CROWN/ntuples/tauid_2024C_mt_all_revised_v1/CROWNFriends/xsec/2024"

SAMPLE="TBbarQtoLNu-t-channel-4FS_TuneCP5_13p6TeV_powheg-madspin-pythia8_RunIII2024Summer24NanoAODv15-150X_mcRun3_2024_realistic_v2-v2"

FRIEND_URL="${XSEC_BASE}/${SAMPLE}/mt/${SAMPLE}_9.root"
```

Prüfe dann die Datei:

```bash
env -u PYTHONHOME -u PYTHONPATH gfal-ls -l "$FRIEND_URL"
```

`env -u` entfernt diese Variablen **nur für diesen einen Aufruf**. Deine ROOT-Umgebung bleibt erhalten. [GNU-Dokumentation](https://www.gnu.org/software/coreutils/manual/html_node/env-invocation.html)

Wenn die Datei angezeigt wird, öffne sie:

```bash
root -l "$FRIEND_URL"
```

Im ROOT-Prompt:

```cpp
auto tree = (TTree*)_file0->Get("ntuple");
tree->GetEntries();
tree->Scan("crossSectionPerEventWeight:numberGeneratedEventsWeight:negative_events_fraction", "", "", 5);
```

Damit siehst du die gespeicherte Crosssection und die beiden anderen Normierungswerte.

> (KingMaker) bash-5.1$ XSEC_BASE="root://cmsdcache-kit-disk.gridka.de//store/user/skaiser/CROWN/ntuples/tauid_2024C_mt_all_revised_v1/CROWNFriends/xsec/2024"
>
> SAMPLE="TBbarQtoLNu-t-channel-4FS_TuneCP5_13p6TeV_powheg-madspin-pythia8_RunIII2024Summer24NanoAODv15-150X_mcRun3_2024_realistic_v2-v2"
>
> FRIEND_URL="${XSEC_BASE}/${SAMPLE}/mt/${SAMPLE}_9.root"
> (KingMaker) bash-5.1$ env -u PYTHONHOME -u PYTHONPATH gfal-ls -l "$FRIEND_URL"
> -rw-------   1 12142 1200       8095 Oct 15 15:59 root://cmsdcache-kit-disk.gridka.de//store/user/skaiser/CROWN/ntuples/tauid_2024C_mt_all_revised_v1/CROWNFriends/xsec/2024/TBbarQtoLNu-t-channel-4FS_TuneCP5_13p6TeV_powheg-madspin-pythia8_RunIII2024Summer24NanoAODv15-150X_mcRun3_2024_realistic_v2-v2/mt/TBbarQtoLNu-t-channel-4FS_TuneCP5_13p6TeV_powheg-madspin-pythia8_RunIII2024Summer24NanoAODv15-150X_mcRun3_2024_realistic_v2-v2_9.root
> (KingMaker) bash-5.1$ root -l "$FRIEND_URL"
> root [0]
> Attaching file root://cmsdcache-kit-disk.gridka.de//store/user/skaiser/CROWN/ntuples/tauid_2024C_mt_all_revised_v1/CROWNFriends/xsec/2024/TBbarQtoLNu-t-channel-4FS_TuneCP5_13p6TeV_powheg-madspin-pythia8_RunIII2024Summer24NanoAODv15-150X_mcRun3_2024_realistic_v2-v2/mt/TBbarQtoLNu-t-channel-4FS_TuneCP5_13p6TeV_powheg-madspin-pythia8_RunIII2024Summer24NanoAODv15-150X_mcRun3_2024_realistic_v2-v2_9.root as _file0...
> (TFile *) 0x3760fc0
> root [1] auto tree = (TTree*)_file0->Get("ntuple");
> root [2] tree->GetEntries();
> root [3] tree->Scan("crossSectionPerEventWeight:numberGeneratedEventsWeight:negative_events_fraction", "", "", 5);
> ************************************************
> *    Row   * crossSect * numberGen * negative_ *
> ************************************************
> *        0 * 47.241001 * 2.259e-08 * 0.9361023 *
> *        1 * 47.241001 * 2.259e-08 * 0.9361023 *
> *        2 * 47.241001 * 2.259e-08 * 0.9361023 *
> *        3 * 47.241001 * 2.259e-08 * 0.9361023 *
> *        4 * 47.241001 * 2.259e-08 * 0.9361023 *
> ************************************************
> root [4]

**Ja, diese XSEC-Friend-Datei ist auf dCache vorhanden, lesbar und enthält die drei benötigten Spalten.**

| Spalte | Gespeicherter Wert | Bedeutung |
|---|---:|---|
| `crossSectionPerEventWeight` | ≈ 47.241 | Wirkungsquerschnitt aus `datasets.json` |
| `numberGeneratedEventsWeight` | ≈ \(2.259\cdot10^{-8}\) | \(1/N_\text{generiert}\) für das gesamte Sample |
| `negative_events_fraction` | ≈ 0.9361023 | Generator-Normierungswert aus `datasets.json` |

Dass die Werte in allen fünf Zeilen gleich sind, ist **beabsichtigt**: Sie beschreiben das Sample und werden für jedes Ereignis gespeichert. Der letzte Wert bedeutet dabei nicht, dass 93,6 % der Ereignisse negative Gewichte hätten.

Die Anzahl der Einträge kannst du ausdrücklich ausgeben:

```cpp
std::cout << tree->GetEntries() << std::endl;
```

Sie sollte mit der Eintragszahl der zugehörigen ursprünglichen Ntuple-Datei übereinstimmen. Das Ergebnis bestätigt zunächst **diese eine Friend-Datei**.

> wie quitte ich root

Im ROOT-Prompt eingeben:

```cpp
.q
```

> wo liegen dann die plots auzs ncontrol ?

<details><summary>2 previous messages</summary>

> Ich schaue kurz nach, welchen Ausgabeordner dein CONTROL-Plotter mit den aktuellen Einstellungen verwendet.
>
> <details><summary>Explored 4 files, a search</summary>
>
> - Read `./tau_id_es_measurement/emb_tau_id_sfs_ul.sh`
> - Read `./run_control.sh`
> - Searched for `output|plots|shapes_ctrl|save|Save|mkdir|vs_jet_wp|vs_ele_wp|tag|category` in `plot_shapes_control_es_shifts.py`
> - Read `./plotting/plot_shapes_control_es_shifts.py`
> - Read `./utils/setup_shapes.sh`
>
> </details>
</details>

Mit deinen aktuellen Einstellungen liegen die Plots hier:

```text
/work/skaiser/Embedding/SMHTT_UL/smhtt_ul/output/plots/First_try_Run3_2024C/shapes_ctrl/Tight/VVLoose/
```

Dort entstehen **PDF- und PNG-Dateien für jede Kategorie**, beispielsweise:

```text
emb_classic_DM0_m_vis.pdf
emb_classic_DM0_m_vis.png
```

Aus deinem `smhtt_ul`-Ordner kannst du nachsehen mit:

```bash
ls -lh output/plots/First_try_Run3_2024C/shapes_ctrl/Tight/VVLoose/
```

Der Speicherort wird in [plot_shapes_control_es_shifts.py:654](./smhtt_ul/plotting/plot_shapes_control_es_shifts.py:654) zusammengesetzt.

> warum heißen die emb_classic

**`emb_classic` beschreibt, wie die Vorhersage für den Plot aufgebaut wird:**

- **`emb`**: Der Beitrag mit echten Tau-Leptonen wird durch das **Embedding-Sample** beschrieben.
- **`classic`**: Die Hintergründe werden klassisch abgeschätzt: **QCD aus der SS-Kontrollregion**, weitere Beiträge aus MC. Es wird keine Fake-Factor-Methode verwendet.

Der Name wird in [plot_shapes_control_es_shifts.py:640](./smhtt_ul/plotting/plot_shapes_control_es_shifts.py:640) festgelegt:

```python
if args.embedding and not args.fake_factor:
    postfix = "emb_classic"
```

Dein CONTROL-Aufruf übergibt `--embedding` und verwendet damit genau diese Variante. `classic` bezeichnet hier die **Methode der Hintergrundschätzung**, nicht das Datenjahr.

> wie funktioniert eog in der Kommandozeile

`eog` öffnet Bilder in einem grafischen Fenster. Für deinen Kontrollplot, aus dem `smhtt_ul`-Ordner:

```bash
eog output/plots/First_try_Run3_2024C/shapes_ctrl/Tight/VVLoose/emb_classic_DM0_m_vis.png &
```

Das **`&`** hält dein Terminal für weitere Befehle frei.

Alle PNG-Plots gemeinsam öffnen:

```bash
eog output/plots/First_try_Run3_2024C/shapes_ctrl/Tight/VVLoose/*.png &
```

Zwischen den Bildern kannst du mit den Pfeiltasten wechseln.

**Bei einer SSH-Verbindung** brauchst du eine grafische Weiterleitung, beispielsweise mit `ssh -X benutzer@server`, sowie einen lokalen X-Server. Ohne diese erscheint häufig `cannot open display`.

> wie sehen die für dich aus ?

<details><summary>6 previous messages</summary>

> Ich schaue mir die erzeugten Kontrollplots an und prüfe, wie Daten und Vorhersage in Form und Ereigniszahl zusammenpassen.
>
> <details><summary>Explored 5 files, 2 lists</summary>
>
> - Read `./plotting/plot_shapes_control_es_shifts.py`
> - Read `./plotting/plot_shapes_control_es_shifts.py`
> - Read `./plotting/plot_shapes_control_es_shifts.py`
> - Read `./plotting/plot_shapes_control_es_shifts.py`
> - Read `./run_control.sh`
> - Listed files in `VVLoose`
> - Listed files in `VVLoose`
>
> </details>
>
> Viewed 3 images
>
> Viewed 6 images
>
> In allen neun Plots liegen die Daten deutlich über der Vorhersage, im Massenpeak häufig etwa um den Faktor zwei. Außerdem schneidet die Achsenskalierung in mehreren Verhältnisdiagrammen die hohen Datenpunkte ab. Ich prüfe noch, ob ich die Ereigniszahlen direkt aus der ROOT-Datei auslesen kann.
>
> <details><summary>Explored 3 files, ran 3 commands</summary>
>
> - Ran `python3 - <<'PY'
> from pathlib import Path
> from importlib.util import find_spec
> path=Path('output/shapes_ctrl/tauid_2024C_mt_all_revised_v1/2024-First_try_Run3_2024C/Tight/VVLoose/mt/m_vis.root')
> print('Histogrammdatei vorhanden:',path.is_file())
> if path.is_file():
>     print('Dateigroesse:',path.stat().st_size)
> print('uproot verfuegbar:',find_spec('uproot') is not None)
> print('ROOT verfuegbar:',find_spec('ROOT') is not None)
> PY`
>
> <details><summary>Explored 3 files</summary>
>
> - Read `./Dumbledraw/Dumbledraw/rootfile_parser_ntuple_processor_inputshapes.py`
> - Read `./plotting/plot_shapes_control_es_shifts.py`
> - Read `./shapes/estimations/defaults.py`
>
> </details>
>
> - Ran `python3 - <<'PY'
> import uproot
> path='output/shapes_ctrl/tauid_2024C_mt_all_revised_v1/2024-First_try_Run3_2024C/Tight/VVLoose/mt/m_vis.root'
> with uproot.open(path) as f:
>     print('Schluesselzahl:',len(f.keys()))
>     keys=[key for key in f.keys(cycle=False) if '#Nominal#' in key and '-DM0#' in key]
>     print('\n'.join(keys))
> PY`
>
> - Ran `python3 - <<'PY'
> import ast, json
> from pathlib import Path
> import numpy as np
> import uproot
> source=ast.parse(Path('Dumbledraw/Dumbledraw/rootfile_parser_ntuple_processor_inputshapes.py').read_text())
> maps={}
> for node in source.body:
>     if isinstance(node,ast.Assign):
>         for target in node.targets:
>             if isinstance(target,ast.Name) and target.id in ('_dataset_map_no_emb','_process_map_no_emb'):
>                 maps[target.id]=ast.literal_eval(node.value)
> ds={**maps['_dataset_map_no_emb'],'EMB':'EMB'}
> ps={**maps['_process_map_no_emb'],'EMB':'Embedded'}
> processes=['QCDEMB','VVJ','TTJ','STJ','ZJ','W','VVL','TTL','STL','ZL','EMB']
> categories=['DM0','DM1','DM1011','DM0_PT20_40','DM1_PT20_40','DM1011_PT20_40','DM0_PT40_200','DM1_PT40_200','DM1011_PT40_200']
> path='output/shapes_ctrl/tauid_2024C_mt_all_revised_v1/2024-First_try_Run3_2024C/Tight/VVLoose/mt/m_vis.root'
> with uproot.open(path) as f:
>     for category in categories:
>         data=f[f'data#mt-{category}#Nominal#m_vis']
>         edges=data.axis().edges()
>         observed=data.values()
>         contents={}
>         for process in processes:
>             key=f'{ds[process]}#mt-{ps[process]}-{category}#Nominal#m_vis'
>             hist=f[key]
>             assert np.array_equal(edges,hist.axis().edges()),(category,process)
>             contents[process]=hist.values()
>         prediction=np.sum(list(contents.values()),axis=0)
>         ratio=np.divide(observed,prediction,out=np.full_like(observed,np.nan,dtype=float),where=prediction!=0)
>         centers=(edges[:-1]+edges[1:])/2
>         peak=(centers>50)&(centers<90)
>         print(json.dumps({'category':category,'data_events':round(float(observed.sum()),1),'prediction_events':round(float(prediction.sum()),1),'data_over_prediction':round(float(observed.sum()/prediction.sum()),3),'embedding_events':round(float(contents['EMB'].sum()),1),'qcd_events':round(float(contents['QCDEMB'].sum()),1),'peak_ratio_50_90': [round(float(np.nanmin(ratio[peak])),2),round(float(np.nanmax(ratio[peak])),2)],'ratio_bins_above_1p75':int(np.sum(ratio>1.75))}))
> PY`
>
> </details>
</details>

Ich habe **alle neun Plots und die zugehörige ROOT-Datei** geprüft. **Die Vorhersage liegt deutlich unter den Daten.**

Die aufsummierten Ereigniszahlen zeigen das klar:

| Kategorie | Daten | Vorhersage, gerundet | Daten / Vorhersage |
|---|---:|---:|---:|
| DM 0 | 14.586 | 8.356 | **1,75** |
| DM 1 | 35.939 | 20.231 | **1,78** |
| DM 10+11 | 17.089 | 9.448 | **1,81** |

Das gleiche Muster tritt in beiden \(p_T\)-Bereichen auf. Im Massenpeak liegen die Daten häufig ungefähr doppelt so hoch wie die Vorhersage.

Drei Dinge fallen mir auf:

- **Die Peakpositionen sind grob ähnlich.** Besonders auffällig ist zunächst die insgesamt zu niedrige Vorhersage. Eine reine Verschiebung der Tau-Energie erklärt dieses Muster nicht ohne Weiteres.
- **Im unteren Verhältnisdiagramm fehlen viele Punkte sichtbar:** Seine Obergrenze beträgt meist nur **1,75**. Höhere Verhältnisse werden abgeschnitten. Eine Obergrenze von etwa **3** würde die Abweichung zeigen.
- Das graue Band enthält **nur statistische Unsicherheiten**, noch keine vollständigen systematischen Unsicherheiten.

Ich würde als Nächstes prüfen, ob **Daten und Embedding dieselbe Datenauswahl und Periode abdecken und die vorgesehenen Embedding-Gewichte vollständig angewendet werden**. Der gemeinsame Überschuss in vielen Kategorien macht diese Prüfung besonders sinnvoll.

**Aus dem Verhältnis von etwa 1,8 lässt sich noch kein TauID-Skalierungsfaktor ableiten.** Dafür müssen Normierung, Hintergrundmodell und anschließend der Fit stimmen.

> Wo steht im Code wie 2024C MC skaliert wird wegen der Lumi ?

<details><summary>2 previous messages</summary>

> Ich prüfe, wo die 2024C-Luminosität festgelegt wird und wie sie in das MC-Ereignisgewicht eingeht.
>
> <details><summary>Explored 4 files, 4 searches, a list</summary>
>
> - Read `./config/shapes/process_selection.py`
> - Searched for `lumi|Luminos|weight.expression|weights` in `ntuple_processor.py`
> - Read `./shapes/produce_shapes_tauid_es.py`
> - Read `./run_control.sh`
> - Searched for `lumi_weight|lumi_weight|lumiweight|luminosity|7\.25` in `process_selection.py`
> - Listed files in `output`
> - Searched for `First_try_Run3_2024C.*(ya?ml|log)$`
> - Read `./config/shapes/process_selection.py`
> - Searched for `weight.expression|join\(.*weight|total_weight|event_weight|weight_expr|\.weights` in `ntuple_processor`
>
> </details>
</details>

Das steht in **[process_selection.py:58](./smhtt_ul/config/shapes/process_selection.py:58)**:

```python
elif era == "2024":
    lumi = "7.25"  # fb^-1 für unsere 2024C-Auswahl
```

Die Rückgabe in Zeile 62 erzeugt daraus das Gewicht:

```python
return ("{} * 1000.0".format(lumi), "lumi")
```

Also **\(7{,}25\,\mathrm{fb}^{-1}=7250\,\mathrm{pb}^{-1}\)**. Die Umrechnung passt zur Crosssection in pb.

Dieses Gewicht wird in **[Zeile 199](./smhtt_ul/config/shapes/process_selection.py:199)** in die gemeinsamen MC-Gewichte aufgenommen:

```python
MC_base_process_weights = [
    # weitere Gewichte ...
    lumi_weight(era),
    prefiring_weight(era),
]
```

DY, TT, ST, VV und W übernehmen diese gemeinsamen Gewichte. Beim Histogrammfüllen werden sie in **[ntuple_processor/run.py:320](./smhtt_ul/ntuple_processor/run.py:320)** miteinander multipliziert.

Schematisch erhältst du damit:

\[
w_\mathrm{MC}
=
7250
\times \texttt{crossSectionPerEventWeight}
\times \texttt{numberGeneratedEventsWeight}
\times \text{Generator- und weitere Korrekturen}.
\]

**Für deine Plots wichtig:** Dieser Luminositätsfaktor skaliert die MC-Beiträge. Das orange **Embedding wird separat gewichtet** und bekommt diesen Faktor nicht.

> wie wird embedding gewichtet ?

<details><summary>3 previous messages</summary>

> Ich schaue die aktuelle Gewichtsdefinition für dein 2024-Embedding nach und prüfe, welche Faktoren beim CONTROL-Lauf aktiv sind.
>
> <details><summary>Explored 5 files, 2 searches</summary>
>
> - Searched for `emb_genweight|emb_idsel_wgt|emb_triggersel_wgt|Embedding.*Weight|Embedding.*Selection|embedding.*weight|emb_weight` in `tau_embedding_settings_SFs.py`
> - Read `./config/shapes/process_selection.py`
> - Searched for `^def ZTT_embedded|ZTT_embedded\s*=|emb_genweight|emb_selection_weight|apply_tauid|apply-tauid` in `process_selection.py`
> - Read `./shapes/produce_shapes_tauid_es.py`
> - Read `./ntuple_processor/run.py`
> - Read `./run_control.sh`
> - Read `./tau_id_es_measurement/emb_tau_id_sfs_ul.sh`
>
> </details>
>
> <details><summary>Explored 4 files, 2 searches</summary>
>
> - Read `./shapes/produce_shapes_tauid_es.py`
> - Read `./config/shapes/process_selection.py`
> - Searched for `SelectionSF|selection.*SF|sel_trigger|sel_id|emb_selection` in `embedding.cxx`
> - Read `~/mnt/work/Embedding/Kingmaker_tauID/KingMaker/CROWN/analysis_configurations/tau/producers/embedding.py`
> - Read `~/mnt/work/Embedding/Kingmaker_tauID/KingMaker/CROWN/analysis_configurations/tau/tau_embedding_settings_SFs.py`
> - Searched for `embedding.*selection|Embedding.*Selection|emb_.*selection|muon_sf|muon.*sf|iso_wgt|id_wgt|trg_wgt_single_mu24` in `tau_embedding_settings_SFs.py`
>
> </details>
</details>

**Dein 2024C-Embedding wird beim Histogrammfüllen mit folgendem Produkt gewichtet:**

```python
w_emb = (
    emb_genweight
    * emb_idsel_wgt_1
    * emb_idsel_wgt_2
    * emb_triggersel_wgt
    * iso_wgt_mu_1
    * id_wgt_mu_1
    * trg_wgt_single_mu24
)
```

Das steht in [process_selection.py:519](./smhtt_ul/config/shapes/process_selection.py:519), ergänzt durch den [2024-Zweig ab Zeile 582](./smhtt_ul/config/shapes/process_selection.py:582).

Die Faktoren gehören zu drei Schritten:

| Faktoren | Physikalische Bedeutung |
|---|---|
| `emb_genweight` | Basisgewicht aus der Embedding-Produktion; CROWN übernimmt es aus `genWeight`. |
| `emb_idsel_wgt_1`, `_2`, `emb_triggersel_wgt` | Korrigieren die Auswahlverluste der **ursprünglichen beiden Myonen**, aus denen das Embedding erzeugt wurde. |
| `iso_wgt_mu_1`, `id_wgt_mu_1`, `trg_wgt_single_mu24` | Korrigieren Isolation, Identifikation und Trigger des **Myons im fertigen μτ-Ereignis**. |

Die ursprüngliche Auswahlkorrektur funktioniert über inverse Effizienzen: Würde eine Auswahl beispielsweise nur 80 % der geeigneten Ereignisse behalten, wäre die entsprechende Korrektur \(1/0{,}8=1{,}25\).

**Die beiden Triggergewichte betreffen also unterschiedliche Stufen:** den ursprünglichen Myonpaar-Trigger und den Myon-Trigger deiner μτ-Analyse.

Zusätzlich wirkt

```cpp
gen_match_1 == 4 && gen_match_2 == 5
```

als Faktor **0 oder 1**, um die gewünschte Kombination aus einem Myon aus Tau-Zerfall und einem echten hadronischen Tau auszuwählen.

**In deinem aktuellen CONTROL-Lauf wird kein zusätzlicher TauID-Skalierungsfaktor auf das Embedding angewendet**, weil du diesen erst messen möchtest. Die Working-Point-Schnitte bleiben aktiv. Einen Luminositäts- oder Crosssection-Faktor enthält dieses Embedding-Gewicht nicht.

> Liest es das aus den CROWN ntuples ?

**Ja, diese Gewichte werden direkt aus den CROWN-Ntuples gelesen.** Sie liegen dort als Spalten, sogenannte **Branches**, für jedes Ereignis vor.

Zum Beispiel steht in `process_selection.py`:

```python
("iso_wgt_mu_1", "isoweight")
```

Dabei ist:

- **`iso_wgt_mu_1`** der Branch-Name im CROWN-Ntuple.
- **`isoweight`** der interne Name dieses Gewichts in deiner Analyse.

CROWN stellt die einzelnen Gewichte bei der Ntuple-Produktion bereit. Dein Histogramm-Code liest sie anschließend ereignisweise und multipliziert sie zum Gesamtgewicht.

**Die Berechnung der einzelnen Korrekturfaktoren passiert also vorher in CROWN; ihre Kombination für deine Histogramme passiert hier.**

> aber warum diese Kombi ?

**Die Kombination soll drei verschiedene Effekte korrigieren, die bei der Entstehung deines Embedding-Samples auftreten.**

1. **Gewicht aus der Produktion: `emb_genweight`**

   Dieses Basisgewicht bringt das Ereignis bereits aus der Embedding-Produktion mit.

2. **Verluste bei der ursprünglichen Myonpaar-Auswahl**

   ```python
   emb_idsel_wgt_1 * emb_idsel_wgt_2 * emb_triggersel_wgt
   ```

   Dein Ausgangssample enthält nur Myonpaare, die die ursprüngliche Identifikation und den Trigger bestanden haben. Dadurch fehlen grundsätzlich geeignete Ereignisse. Diese Gewichte gleichen bekannte Auswahlverluste statistisch aus.

   Beide ID-Gewichte werden benötigt, weil **beide ursprünglichen Myonen ausgewählt werden mussten**. Vereinfacht: Werden nur 80 % behalten, korrigiert ein Gewicht von \(1/0{,}8=1{,}25\) diesen Verlust.

3. **Korrekturen für das Myon im fertigen μτ-Ereignis**

   ```python
   iso_wgt_mu_1 * id_wgt_mu_1 * trg_wgt_single_mu24
   ```

   Jetzt betrachtest du das rekonstruierte Myon deiner eigentlichen Analyse. Seine Isolation, Identifikation und Triggerantwort sollen zu den Daten passen. Dafür kommen diese Korrekturfaktoren hinzu.

**Deshalb sind die zwei Triggergewichte keine automatisch doppelte Korrektur:** Das eine betrifft die ursprüngliche Myonpaar-Auswahl, das andere den Trigger deiner fertigen μτ-Auswahl.

Die Faktoren werden multipliziert, weil sie gemeinsam das Ereignisgewicht verändern:

\[
w_\mathrm{EMB}
=
w_\mathrm{Produktion}
\cdot w_\mathrm{Ausgangsauswahl}
\cdot w_\mathrm{Myonkorrekturen}.
\]

Die **TauID-Korrektur bleibt bei deiner Messung ausgeschaltet**, weil du genau diese erst bestimmen möchtest.

Das erklärt die beabsichtigte Kombination. Ob alle verwendeten Faktoren numerisch und hinsichtlich ihrer Definition zu eurem konkreten Sample passen, ist damit noch nicht bestätigt — gerade wegen der beobachteten Normierungsabweichung.

> zeige mir wie die einzelnen Faktoren in meinem CROWN repo bestimmtz werden und woher :     * emb_idsel_wgt_1
>     * emb_idsel_wgt_2
>     * emb_triggersel_wgt

<details><summary>5 previous messages</summary>

> Ich verfolge die drei Gewichte in deinem lokalen CROWN-Repository: vom Ntuple-Branch über die Berechnungsfunktion bis zur verwendeten Korrekturdatei.
>
> <details><summary>Explored 3 files, 2 searches, ran a command</summary>
>
> <details><summary>Explored 3 files</summary>
>
> - Read `~/mnt/work/Embedding/Kingmaker_tauID/KingMaker/CROWN/analysis_configurations/tau/producers/embedding.py`
> - Read `~/mnt/work/Embedding/Kingmaker_tauID/KingMaker/CROWN/analysis_configurations/tau/tau_embedding_settings_SFs.py`
> - Read `~/mnt/work/Embedding/Kingmaker_tauID/KingMaker/CROWN/src/embedding.cxx`
>
> </details>
>
> - Ran `pwd
> rg --files -g AGENTS.md -g 'embedding*.cxx' -g 'embedding*.h' -g 'embeddingselection_2024C*' -g '*embedding*2024C*' -g 'tau_embedding_settings_SFs.py' -g 'embedding.py' -g 'config_run3_v15_tau_embedding_tauid_es_sf.py' /home/sebastian/mnt/work/Embedding/Kingmaker_tauID/KingMaker/CROWN`
>
> <details><summary>Explored 2 searches</summary>
>
> - Searched for `embeddingselection_2024C|m_sel_trg_kit_ratio|EmbID_pt_eta_bins|Inhouse|Mu17|GlobalMuon.LooseID` in `tau`
> - Searched for `EmbeddingGenPair|gen_pt_1|gen_eta_1|gen_pt_2|gen_eta_2` in `genparticles.py`
>
> </details>
>
> </details>
>
> <details><summary>Explored 2 files, a search, a list, ran a command</summary>
>
> <details><summary>Explored 2 files, a search, a list</summary>
>
> - Read `~/mnt/work/Embedding/Kingmaker_tauID/KingMaker/CROWN/analysis_configurations/tau/producers/genparticles.py`
> - Read `~/mnt/work/Embedding/Kingmaker_tauID/KingMaker/CROWN/analysis_configurations/tau/config_run3_v15_tau_embedding_tauid_es_sf.py`
> - Searched for `EmbeddingGenPair|EmbeddingGenPair|GenPairEmbedding|FindEmbedding|Embedding.*Pair` in `genparticles.cxx`
> - Listed files in `embedding`
>
> </details>
>
> - Ran `python3 - <<'PY'
> import gzip, json
> from pathlib import Path
> p=Path('/home/sebastian/mnt/work/Embedding/Kingmaker_tauID/KingMaker/CROWN/data/embedding/embeddingselection_2024C.json.gz')
> with gzip.open(p,'rt') as h:d=json.load(h)
> print('TOP-LEVEL KEYS:',list(d))
> for key,value in d.items():
>     if key not in ('corrections','compound_corrections'):print(key, json.dumps(value,ensure_ascii=False)[:6000])
> for c in d['corrections']:
>     print('\nCORRECTION',c['name'])
>     print('DESCRIPTION:',c.get('description'))
>     print('VERSION:',c.get('version'))
>     print('INPUTS:',json.dumps(c.get('inputs'),ensure_ascii=False))
>     print('OUTPUT:',json.dumps(c.get('output'),ensure_ascii=False))
>     for k in c:
>         if k not in ('name','description','version','inputs','output','data'):print(k,json.dumps(c[k],ensure_ascii=False)[:2000])
>     def structure(node,depth=0):
>         if not isinstance(node,dict):return
>         prefix='  '*depth
>         typ=node.get('nodetype')
>         if typ:print(prefix+'NODE '+typ)
>         for k in ('input','inputs','edges','flow','expression','parser','variables','parameters','value'):
>             if k in node:
>                 s=json.dumps(node[k],ensure_ascii=False)
>                 print(prefix+k+': '+(s if len(s)<1800 else s[:1800]+'...'))
>         content=node.get('content')
>         if isinstance(content,list):
>             print(prefix+'content count: '+str(len(content)))
>             if content:
>                 print(prefix+'first content: '+json.dumps(content[0],ensure_ascii=False)[:1800])
>                 print(prefix+'last content: '+json.dumps(content[-1],ensure_ascii=False)[:600])
>                 if isinstance(content[0],dict):structure(content[0],depth+1)
>         if isinstance(node.get('content'),dict):structure(node['content'],depth+1)
>         if isinstance(node.get('rule'),dict):structure(node['rule'],depth+1)
>     structure(c['data'])
> PY`
>
> </details>
>
> Die drei Branches werden aus einer gemeinsamen Datei `embeddingselection_2024C.json.gz` befüllt. Sie enthält bereits inverse Effizienzen für die ursprüngliche Myonpaar-Auswahl. Ich habe auch das Skript gefunden, das diese Datei erzeugt, und prüfe die verwendeten Messungen und die Triggerformel.
>
> <details><summary>Explored a file, ran a command</summary>
>
> <details><summary>Explored a file</summary>
>
> - Read `~/mnt/work/Embedding/Val_Plots_Thesis_Brommer-SF/final_presentation/Umwandlung_tau_ID_nur_selection_SF_in_spark/create_embeddingselection_2024C_json.py`
>
> </details>
>
> - Ran `python3 - <<'PY'
> import gzip,json,bisect,hashlib
> from pathlib import Path
> p=Path('/home/sebastian/mnt/work/Embedding/Kingmaker_tauID/KingMaker/CROWN/data/embedding/embeddingselection_2024C.json.gz')
> with gzip.open(p,'rt') as f: d=json.load(f)
> corrections={c['name']:c for c in d['corrections']}
> def evaluate(node,parameters):
>     if isinstance(node,(int,float)):return float(node)
>     assert node['nodetype']=='binning',node.get('nodetype')
>     idx=bisect.bisect_right(node['edges'],parameters[node['input']])-1
>     if node.get('flow')=='clamp':idx=max(0,min(idx,len(node['content'])-1))
>     assert 0<=idx<len(node['content'])
>     return evaluate(node['content'][idx],parameters)
> pt1,eta1,pt2,eta2=35.0,0.5,25.0,1.3
> id1=evaluate(corrections['EmbID_pt_eta_bins']['data'],{'pt':pt1,'abs(eta)':abs(eta1)})
> id2=evaluate(corrections['EmbID_pt_eta_bins']['data'],{'pt':pt2,'abs(eta)':abs(eta2)})
> trg=evaluate(corrections['m_sel_trg_kit_ratio']['data'],{'pt_1':pt1,'abs(eta_1)':abs(eta1),'pt_2':pt2,'abs(eta_2)':abs(eta2)})
> print(json.dumps({'example_kinematics':{'pt1':pt1,'eta1':eta1,'pt2':pt2,'eta2':eta2},'id1':id1,'id2':id2,'trigger':trg,'product_selection':id1*id2*trg,'inverse_values':{'id_eff1':1/id1,'id_eff2':1/id2,'trigger_event_eff':1/trg}},indent=2))
> print('CROWN JSON sha256:',hashlib.sha256(p.read_bytes()).hexdigest())
> PY`
>
> </details>
</details>

In deinem lokalen CROWN kommen **alle drei Faktoren aus derselben Korrekturdatei**:

[embeddingselection_2024C.json.gz](~/mnt/work/Embedding/Kingmaker_tauID/KingMaker/CROWN/data/embedding/embeddingselection_2024C.json.gz)

Welche Datei und welche Einträge verwendet werden, steht in [tau_embedding_settings_SFs.py:58](~/mnt/work/Embedding/Kingmaker_tauID/KingMaker/CROWN/analysis_configurations/tau/tau_embedding_settings_SFs.py:58):

```python
"2024": "data/embedding/embeddingselection_2024C.json.gz"
```

Die Einträge heißen `EmbID_pt_eta_bins` für die ID und `m_sel_trg_kit_ratio` für den Trigger.

**1. `emb_idsel_wgt_1` und `emb_idsel_wgt_2`**

Beide verwenden **dieselbe ID-Korrekturtabelle**, ausgewertet für jeweils eines der ursprünglichen Myonen:

| Gespeicherter Branch | Eingaben |
|---|---|
| `emb_idsel_wgt_1` | `gen_pt_1`, `gen_eta_1` |
| `emb_idsel_wgt_2` | `gen_pt_2`, `gen_eta_2` |

Das wird in [producers/embedding.py:38](~/mnt/work/Embedding/Kingmaker_tauID/KingMaker/CROWN/analysis_configurations/tau/producers/embedding.py:38) festgelegt:

```python
input=[q.gen_pt_1, q.gen_eta_1],
output=[q.emb_idsel_wgt_1],
```

Für das zweite Myon steht direkt darunter derselbe Aufruf mit `_2`.

Die C++-Funktion schlägt den Tabellenwert anhand von \(p_T\) und \(|\eta|\) nach, siehe [src/embedding.cxx:111](~/mnt/work/Embedding/Kingmaker_tauID/KingMaker/CROWN/src/embedding.cxx:111):

```cpp
sf = evaluator->evaluate({pt, std::abs(eta)});
```

**Die Tabelle enthält bereits den Kehrwert der gemessenen ID-Effizienz:**

\[
w_{\mathrm{ID},1}=\frac{1}{\epsilon_{\mathrm{ID}}(p_{T,1},|\eta_1|)},
\qquad
w_{\mathrm{ID},2}=\frac{1}{\epsilon_{\mathrm{ID}}(p_{T,2},|\eta_2|)}.
\]

**2. `emb_triggersel_wgt`**

Hier werden die Koordinaten **beider ursprünglichen Myonen gemeinsam** verwendet. Das steht in [producers/embedding.py:33](~/mnt/work/Embedding/Kingmaker_tauID/KingMaker/CROWN/analysis_configurations/tau/producers/embedding.py:33):

```python
input=[q.gen_pt_1, q.gen_eta_1, q.gen_pt_2, q.gen_eta_2],
output=[q.emb_triggersel_wgt],
```

CROWN liest damit den vierdimensionalen Tabellenwert aus `m_sel_trg_kit_ratio`, siehe [src/embedding.cxx:62](~/mnt/work/Embedding/Kingmaker_tauID/KingMaker/CROWN/src/embedding.cxx:62).

Dieser Wert ist bereits

\[
w_{\mathrm{Trigger}}=\frac{1}{\epsilon_{\mathrm{Myonpaartrigger}}}.
\]

**3. Woher kommen die Zahlen in dieser JSON-Datei?**

Ich habe das zugehörige [Erzeugungsskript](~/mnt/work/Embedding/Val_Plots_Thesis_Brommer-SF/final_presentation/Umwandlung_tau_ID_nur_selection_SF_in_spark/create_embeddingselection_2024C_json.py:31) gefunden. Seine gespeicherte Ausgabe ist nach dem Entpacken **inhaltlich bytegleich mit deiner CROWN-Datei**.

Es liest drei vorbereitete Dateneffizienzen ein:

- **GlobalMuon + LooseID**, relativ zu `MuonObjects`;
- **Mu8_TrkIsoVVL**, relativ zu GlobalMuon + LooseID;
- **Mu17_TrkIsoVVL**, relativ zu GlobalMuon + LooseID.

Die ID-Effizienz wird [hier invertiert](~/mnt/work/Embedding/Val_Plots_Thesis_Brommer-SF/final_presentation/Umwandlung_tau_ID_nur_selection_SF_in_spark/create_embeddingselection_2024C_json.py:400). Der Trigger wird [hier aus beiden Bein-Zuordnungen kombiniert](~/mnt/work/Embedding/Val_Plots_Thesis_Brommer-SF/final_presentation/Umwandlung_tau_ID_nur_selection_SF_in_spark/create_embeddingselection_2024C_json.py:348):

\[
\epsilon_{\mathrm{Trigger}}
=
\epsilon_{8,1}\epsilon_{17,2}
+\epsilon_{8,2}\epsilon_{17,1}
-\epsilon_{17,1}\epsilon_{17,2}.
\]

Das berücksichtigt „Myon 1 erfüllt Mu8 und Myon 2 Mu17“ sowie die umgekehrte Zuordnung; der letzte Term korrigiert die Überlappung gemäß der verwendeten Formel.

**CROWN misst diese Effizienzen also nicht neu.** Es liest die vorberechneten inversen Effizienzen aus der JSON und schreibt sie ereignisweise in deine Ntuples. Die konkreten Fits hinter den drei Eingangseffizienzen sind in dieser JSON selbst nicht dokumentiert.

> das ist alles konsistent mit meiner Anwendung in /work/skaiser/Embedding/Val_Plots_Thesis_Brommer-SF/final_presentation/06_closure_revised/leading_subleading_muon_pt_isomu24_drmatched.py ? Prüf genau ob das passt

<details><summary>5 previous messages</summary>

> Ich vergleiche die Gewichtsformeln, ihre Eingaben und die Auswahlbedingungen mit deinem Closure-Skript. Dabei prüfe ich auch, ob beide Anwendungen dieselben Effizienzdateien und Triggerdefinitionen verwenden.
>
> <details><summary>Explored 2 files, 2 searches, a list</summary>
>
> - Read `~/mnt/work/Embedding/Val_Plots_Thesis_Brommer-SF/final_presentation/06_closure_revised/leading_subleading_muon_pt_isomu24_drmatched.py`
> - Searched for `weight|Weight|eff|Eff|json|JSON|selection|sel_|isomu|IsoMu|Muon|muon|threshold|Mu17|Mu8|gen_` in `leading_subleading_muon_pt_isomu24_drmatched.py`
> - Listed files in `06_closure_revised`
> - Read `~/mnt/work/Embedding/Kingmaker_tauID/KingMaker/CROWN/analysis_configurations/tau/producers/genparticles.py`
> - Searched for `truegen_mother_pdgid|truegen_daughter_1_pdgid|truegen_daugher_2_pdgid|EmbeddingGenPair` in `tau_embedding_settings_SFs.py`
>
> </details>
>
> <details><summary>Explored 3 files, ran a command</summary>
>
> - Ran `python3 - <<'PY'
> from pathlib import Path
> from importlib.util import find_spec
> for name in ('numpy','awkward','correctionlib','uproot','ROOT'):
>     print(name, bool(find_spec(name)))
> for p in [Path('/home/sebastian/mnt/work/Embedding/Val_Plots_Thesis_Brommer-SF/final_presentation/06_closure_revised'),Path('/home/sebastian/mnt/work/Embedding/Val_Plots_Thesis_Brommer-SF/final_presentation/Umwandlung_tau_ID_nur_selection_SF_in_spark')]:
>     print(p)
>     for f in p.iterdir():
>         if f.name.endswith(('.png','.pdf','.md')):
>             print(f.name)
> PY`
>
> <details><summary>Explored 3 files</summary>
>
> - Read `~/mnt/work/Embedding/Val_Plots_Thesis_Brommer-SF/final_presentation/06_closure_revised/leading_subleading_muon_pt_isomu24_drmatched.py`
> - Read `~/mnt/work/Embedding/Kingmaker_tauID/KingMaker/CROWN/analysis_configurations/tau/tau_embedding_settings_SFs.py`
> - Read `~/mnt/work/Embedding/Kingmaker_tauID/KingMaker/CROWN/analysis_configurations/tau/producers/embedding.py`
>
> </details>
>
> </details>
>
> Die Formel für die drei Quellgewichte stimmt überein. Die verwendeten Tabellen sind aber verschieden: Dein Closure-Skript nutzt vorzeichenabhängiges `eta`, die aktuelle CROWN-Datei `abs(eta)`. Auch bei den Korrekturen des rekonstruierten Myons gibt es Unterschiede; ich vergleiche gerade die Zahlenwerte und die jeweiligen Bezugsselektionen.
>
> <details><summary>Explored 4 files, ran a command</summary>
>
> <details><summary>Explored 4 files</summary>
>
> - Read `~/mnt/work/Embedding/Kingmaker_tauID/KingMaker/CROWN/analysis_configurations/tau/tau_triggersetup.py`
> - Read `~/mnt/work/Embedding/Kingmaker_tauID/KingMaker/CROWN/analysis_configurations/tau/tau_embedding_settings_SFs.py`
> - Read `~/mnt/work/Embedding/Kingmaker_tauID/KingMaker/CROWN/analysis_configurations/tau/producers/muons.py`
> - Read `~/mnt/work/Embedding/Val_Plots_Thesis_Brommer-SF/final_presentation/06_closure_revised/direct_source_reco_matching.py`
>
> </details>
>
> - Ran `python3 - <<'PY'
> from pathlib import Path
> import gzip,json,bisect
> base=Path('/home/sebastian/mnt/work/Embedding')
> closure=base/'Val_Plots_Thesis_Brommer-SF/final_presentation/06_closure_revised'
> payload=base/'Kingmaker_tauID/KingMaker/CROWN/data/embedding/embeddingselection_2024C.json.gz'
> with gzip.open(payload,'rt') as h: packaged={c['name']:c for c in json.load(h)['corrections']}
> def get_correction(p,name):
>     with open(p) as h:return next(c for c in json.load(h)['corrections'] if c['name']==name)
> def ev(node,parameters):
>     if isinstance(node,(int,float)):return float(node)
>     if node['nodetype']=='binning':
>         i=bisect.bisect_right(node['edges'],parameters[node['input']])-1
>         if node.get('flow')=='clamp':i=max(0,min(i,len(node['content'])-1))
>         if i<0 or i>=len(node['content']):raise ValueError('Outside domain')
>         return ev(node['content'][i],parameters)
>     if node['nodetype']=='category':
>         return ev(next(x['value'] for x in node['content'] if x['key']==parameters[node['input']]),parameters)
>     raise ValueError(node['nodetype'])
> idc=get_correction(closure/'NUM_GlobalMuons_and_LooseID_DEN_MuonObjects_eta_pt_DATAeff_schemaV2.json','NUM_GlobalMuons_and_LooseID_DEN_MuonObjects_DATAeff')
> m8=get_correction(closure/'Trigger_eff_data_filterbit/NUM_Mu8_TrkIsoVVL_DEN_GlobalMuons_and_LooseID_eta_pt_DATAeff_schemaV2.json','NUM_Mu8_TrkIsoVVL_DEN_GlobalMuons_and_LooseID_DATAeff')
> m17=get_correction(closure/'Trigger_eff_data_filterbit/NUM_Mu17_TrkIsoVVL_DEN_GlobalMuons_and_LooseID_eta_pt_DATAeff_schemaV2.json','NUM_Mu17_TrkIsoVVL_DEN_GlobalMuons_and_LooseID_DATAeff')
> def evaluate_signed(c,p,e):
>     pars={inp['name']:(e if inp['name']=='eta' else p if inp['name']=='pt' else 'value') for inp in c['inputs']}
>     return ev(c['data'],pars)
> for p1,e1,p2,e2 in [(35,.5,25,1.3),(35,-.5,25,-1.3),(35,.5,23,1.7)]:
>     i1,i2=evaluate_signed(idc,p1,e1),evaluate_signed(idc,p2,e2)
>     a,b=evaluate_signed(m8,p1,e1),evaluate_signed(m8,p2,e2)
>     c,d=evaluate_signed(m17,p1,e1),evaluate_signed(m17,p2,e2)
>     wclosure=1/(i1*i2*(a*d+b*c-c*d))
>     wpack=ev(packaged['EmbID_pt_eta_bins']['data'],{'pt':p1,'abs(eta)':abs(e1)})*ev(packaged['EmbID_pt_eta_bins']['data'],{'pt':p2,'abs(eta)':abs(e2)})*ev(packaged['m_sel_trg_kit_ratio']['data'],{'pt_1':p1,'abs(eta_1)':abs(e1),'pt_2':p2,'abs(eta_2)':abs(e2)})
>     print((p1,e1,p2,e2),'closure=',round(wclosure,10),'CROWN=',round(wpack,10),'relative %=',round(100*(wpack/wclosure-1),4))
> PY`
>
> </details>
</details>

**Nicht vollständig. Die Formel passt, aber die aktuellen Kalibrierungen und Teile der Anwendung unterscheiden sich.** Ich habe dafür Quellcode und tatsächliche JSON-Werte verglichen.

**1. Die Formel für die drei Quellgewichte stimmt überein.**

Dein [Closure-Skript ab Zeile 410](~/mnt/work/Embedding/Val_Plots_Thesis_Brommer-SF/final_presentation/06_closure_revised/leading_subleading_muon_pt_isomu24_drmatched.py:410) berechnet:

\[
w_\mathrm{Quelle}
=\frac{1}{\epsilon_{\mathrm{ID},1}\epsilon_{\mathrm{ID},2}\epsilon_{\mathrm{Mu17+Mu8}}}.
\]

Das entspricht mathematisch:

```python
emb_idsel_wgt_1 * emb_idsel_wgt_2 * emb_triggersel_wgt
```

Auch die Mu8/Mu17-OR-Formel und die vorgesehenen Schwellen von 10 beziehungsweise 17 GeV stimmen überein.

**2. Die verwendeten Effizienzwerte sind jedoch verschieden.**

Deine [Closure lädt vorzeichenabhängige `eta`-Tabellen](~/mnt/work/Embedding/Val_Plots_Thesis_Brommer-SF/final_presentation/06_closure_revised/leading_subleading_muon_pt_isomu24_drmatched.py:51). Die aktuelle CROWN-Korrektur basiert auf **`abs(eta)`-Tabellen**. Außerdem übergibt [CROWNs C++-Funktion ausdrücklich `std::abs(eta)`](~/mnt/work/Embedding/Kingmaker_tauID/KingMaker/CROWN/src/embedding.cxx:111).

Ich habe dieselben hypothetischen Ausgangsmyonen in beiden Kalibrierungen ausgewertet:

| \((p_{T,1},\eta_1);(p_{T,2},\eta_2)\) | Closure: drei Quellgewichte | CROWN: drei Quellgewichte |
|---|---:|---:|
| \((35,+0{,}5);(25,+1{,}3)\) | 1,09353 | 1,10085 |
| \((35,-0{,}5);(25,-1{,}3)\) | 1,11205 | 1,10085 |
| \((35,+0{,}5);(23,+1{,}7)\) | 1,19627 | 1,11554 |

Im letzten Beispiel liegt CROWN **6,75 % niedriger**. Das ist ein tatsächlicher Kalibrierungsunterschied, nicht bloß JSON-Schema V1 gegenüber V2.

Eine \(|\eta|\)-Kalibrierung ist nicht grundsätzlich falsch. Sie reproduziert aber **nicht exakt deinen aktuellen Closure-Weg**.

**3. Auch die Eingabekoordinaten müssen noch ereignisweise abgeglichen werden.**

Die Closure verwendet direkt:

```text
TauEmbedding_ptLeadingMuon / etaLeadingMuon
TauEmbedding_ptTrailingMuon / etaTrailingMuon
```

CROWN verwendet dagegen `gen_pt_1/2` und `gen_eta_1/2`, die aus `GenPart` aufgebaut werden. Sie sollen die Ausgangsmyon-Kinematik repräsentieren; **ihre numerische Gleichheit ist durch den Code allein nicht bewiesen**.

Außerdem filtert die Closure den gültigen Source-Phasenraum ausdrücklich. Die CROWN-Tabelle verwendet außerhalb ihrer Grenzen `clamp`, also den jeweiligen Randwert.

**4. Die anschließenden Myonkorrekturen sind anders zusammengesetzt.**

Deine Closure verlangt explizit **Tracker + Global + MediumID + TightPFIso** und korrigiert diese Kette für beide Myonen.

CROWN verlangt keinen separaten GlobalMuon-Schnitt und verwendet [andere bedingte ID-/Iso-Korrekturen](~/mnt/work/Embedding/Kingmaker_tauID/KingMaker/CROWN/analysis_configurations/tau/tau_embedding_settings_SFs.py:100). Deshalb darf man dort **nicht einfach zusätzlich den GlobalMuon-Faktor hineinmultiplizieren**: Auswahl und Korrekturdefinition müssten gemeinsam angepasst werden.

Beim IsoMu24 stimmt die zugrunde liegende Einzelmyon-Kalibrierung in allen **198 geprüften Bins** überein. Zwei Myonen mit Ereignis-OR in der Closure gegenüber einem Myon in μτ sind eine physikalisch begründete unterschiedliche Anwendung.

Das Trigger-Matching ist allerdings ebenfalls verschieden:

- Closure: \(\Delta R<0{,}03\), zusätzlich Triggerobjekt-\(p_T>25\) GeV.
- CROWN: \(\Delta R<0{,}4\), ohne diesen zusätzlichen Triggerobjekt-\(p_T\)-Schnitt.

**5. Weitere geprüfte Punkte**

- **Golden JSON:** identisch.
- **`emb_genweight`:** wird in SMHTT multipliziert, in deiner Closure nicht gelesen. Ob das für die unterschiedlichen Embedding-Produktionen relevant ist, muss anhand der tatsächlichen Werte geprüft werden.

Wenn deine Closure die verbindliche Referenz sein soll, wäre der erste konkrete Schritt, **die drei Quellkorrekturen samt vorzeichenabhängiger η-Auswertung konsistent nach CROWN zu übertragen**. Nur die JSON-Datei auszutauschen reicht wegen `std::abs(eta)` nicht.

Diese Befunde erklären den beobachteten Faktor zwei noch nicht. Ich habe Tabellenwerte und Code geprüft, keine Ereignisse neu ausgewertet und keine Dateien geändert.

> Nee es ging mir nur um die Formel, dass CROWN abs eta verwendet ist mir klar

**Ja, für die drei ursprünglichen Auswahlgewichte ist die Formel konsistent.** Ich hatte den Vergleich zu weit ausgeweitet.

Deine Closure berechnet:

```python
trigger_eff = (
    mu8_1 * mu17_2
    + mu17_1 * mu8_2
    - mu17_1 * mu17_2
)

weight = 1.0 / (id_1 * id_2 * trigger_eff)
```

CROWN bereitet dieselbe Rechnung in drei getrennten Faktoren vor:

```python
emb_idsel_wgt_1 = 1.0 / id_1
emb_idsel_wgt_2 = 1.0 / id_2
emb_triggersel_wgt = 1.0 / trigger_eff
```

Dein SMHTT-Code multipliziert diese anschließend:

\[
\frac{1}{id_1}\cdot\frac{1}{id_2}\cdot\frac{1}{\epsilon_\mathrm{Trigger}}
=
\frac{1}{id_1\,id_2\,\epsilon_\mathrm{Trigger}}.
\]

**Die ID jedes Ausgangsmyons und die gemeinsame Trigger-Effizienz werden jeweils genau einmal invertiert. An dieser Formel musst du nichts ändern.**

> das war Jans Antwort zu den shapes : Da ist etwas falsch konfiguriert oder fehlt. DY+EMB ist entweder zu wenig oder ein trigger/ trigger weight wird falsch verwendet. Es sollte nicht so eine große Diskrepanz herrschen. Kannst du auch noch den mm channel plotten/ shapes produzieren?
>
> wie kann ich mm produzieren und siehst du Fehler im Code ?

<details><summary>7 previous messages</summary>

> Ich prüfe, wie der aktuelle Shape-Produzent den μμ-Kanal unterstützt und welche Einstellungen dafür nötig sind. Parallel suche ich im μτ-Ablauf nach konkreten Problemen bei DY/Embedding, Triggerauswahl und Triggergewichten.
>
> <details><summary>Explored 2 files, 2 searches, ran a command</summary>
>
> <details><summary>Explored 2 files, 2 searches</summary>
>
> - Read `./config/shapes/channel_selection.py`
> - Read `./config/shapes/process_selection.py`
> - Searched for `"mm"|"EMB"|Run2024|Muon[01]` in `file_names_2024C_revised.py`
> - Searched for `mm|muon_2|ZTT|EMB|m_vis` in `tauid_measurement_binning.py`
>
> </details>
>
> - Ran `pwd
> nl -ba run_control.sh
> nl -ba tau_id_es_measurement/emb_tau_id_sfs_ul.sh | sed -n '1,55p'
> nl -ba tau_id_es_measurement/emb_tau_id_sfs_ul.sh | sed -n '123,191p'
> nl -ba shapes/produce_shapes_tauid_es.py | sed -n '249,274p'
> nl -ba shapes/produce_shapes_tauid_es.py | sed -n '412,463p'
> nl -ba shapes/produce_shapes_tauid_es.py | sed -n '472,548p'`
>
> </details>
>
> <details><summary>Explored 7 files, a search, a list</summary>
>
> - Read `./plotting/plot_shapes_control_es_shifts.py`
> - Read `./config/shapes/control_binning.py`
> - Searched for `"mm"|m_vis` in `control_binning.py`
> - Listed files in `First_try_Run3_2024C`
> - Read `./shapes/utils.py`
> - Read `./config/shapes/process_selection.py`
> - Read `./config/shapes/tauid_measurement_binning.py`
> - Read `./config/shapes/channel_selection.py`
> - Read `./shapes/produce_shapes_tauid_es.py`
>
> </details>
>
> <details><summary>Ran a command</summary>
>
> - Ran `python3 - <<'PY'
> import json, uproot
> path='output/shapes_ctrl/tauid_2024C_mt_all_revised_v1/2024-First_try_Run3_2024C/Tight/VVLoose/mt/m_vis.root'
> with uproot.open(path) as f:
>     for c in ['DM0','DM1','DM1011']:
>         def total(k):return float(f[k].values().sum())
>         selected={k.split('#')[0]+' '+k.split('#')[1].removeprefix('mt-').removesuffix('-'+c):round(total(k),2) for k in f.keys(cycle=False) if '#Nominal#m_vis' in k and k.split('#')[1].endswith('-'+c)}
>         mcprocs=['DY#mt-DY-ZTT','DY#mt-DY-ZL','DY#mt-DY-ZJ','TT#mt-TT-TTT','TT#mt-TT-TTL','TT#mt-TT-TTJ','ST#mt-ST-STT','ST#mt-ST-STL','ST#mt-ST-STJ','VV#mt-VV-VVT','VV#mt-VV-VVL','VV#mt-VV-VVJ','W#mt-W','QCDMC#mt-QCDMC']
>         fullmc=sum(total(k+'-'+c+'#Nominal#m_vis') for k in mcprocs)
>         data=total('data#mt-'+c+'#Nominal#m_vis')
>         print(json.dumps({'category':c,'yields':selected,'sum_MC_with_QCDMC':round(fullmc,2),'data_over_MC':round(data/fullmc,3)}))
> PY`
>
> </details>
>
> <details><summary>Explored 4 files, a search, ran a command</summary>
>
> <details><summary>Explored 4 files, a search</summary>
>
> - Read `~/mnt/work/Embedding/Kingmaker_tauID/KingMaker/CROWN/analysis_configurations/tau/config_run3_v15_tau_embedding_tauid_es_sf.py`
> - Read `~/mnt/work/Embedding/Kingmaker_tauID/KingMaker/CROWN/analysis_configurations/tau/producers/event.py`
> - Searched for `EvenID|EvenEvent|event_number %|event.*%.*2` in `event.hxx`
> - Read `./friends/build_friend_tree.py`
> - Read `./tau_id_es_measurement/emb_tau_id_sfs_ul.sh`
>
> </details>
>
> - Ran `python3 - <<'PY'
> from pathlib import Path
> import json,yaml
> base=Path('/home/sebastian/mnt/work/Embedding/Kingmaker_tauID/KingMaker/sample_database/nanoAOD_v15')
> path=base/'datasets.json'
> d=json.loads(path.read_text())
> for nick in ('Muon0_Run2024C-MINIv6NANOv15-v1','Muon1_Run2024C-MINIv6NANOv15-v1','Run2024_MuTauEmbedding','Run2024_MuMuEmbedding'):
>     sample=d[nick]
>     print(nick,'keys=',list(sample))
>     print('nevents',sample.get('nevents'),'files',len(sample.get('filelist',sample.get('files',[]))))
>     print('paths hint',str(sample)[:260])
> p=Path('validation_database/First_try_Run3_2024C/2024_mt_EMB.yaml')
> a=yaml.safe_load(p.read_text())
> print('CachedEMB files',len(a['files']))
> print('Metadataeventbranch:', 'event' in a.get('varset',{}))
> PY`
>
> </details>
>
> Ich habe zwei konkrete Normierungsverdachtsfälle gefunden: CROWN behält für 2024-MC nur gerade Ereignisnummern, ohne dass ich eine Kompensation in der XSEC-/Histogramm-Normierung sehe. Außerdem enthält die aktuelle μτ-Embedding-Eingabeliste nur Muon0, während die Daten Muon0 und Muon1 enthalten. Beides könnte eine große Unterzählung erklären; ob es die bereits erzeugten Ntuples betrifft, muss noch geprüft werden. Für μμ fehlen zusätzlich drei 2024-Erweiterungen im aktuellen Code.
>
> <details><summary>Explored 7 files, a search</summary>
>
> - Read `./shapes/estimations/qcd.py`
> - Read `./shapes/utils.py`
> - Searched for `process.selection` in `produce_shapes_tauid_es.py`
> - Read `./shapes/produce_shapes_tauid_es.py`
> - Read `./config/shapes/file_names_2024C_revised.py`
> - Read `~/mnt/work/Embedding/Kingmaker_tauID/KingMaker/sample_database/nanoAOD_v15/2024/embedding/Run2024_MuTauEmbedding.json`
> - Read `~/mnt/work/Embedding/Kingmaker_tauID/KingMaker/sample_database/nanoAOD_v15/2024/embedding/Run2024_MuMuEmbedding.json`
> - Read `~/mnt/work/Embedding/Kingmaker_tauID/KingMaker/CROWN/include/event.hxx`
>
> </details>
</details>

**Ja. Ich finde zwei konkrete Normierungsverdachtsfälle. Außerdem ist der μμ-Pfad für 2024 noch nicht vollständig eingerichtet.** Ich habe nichts geändert.

**1. CROWN halbiert die 2024-MC-Ereignisse**

In [der Produktionskonfiguration:947](~/mnt/work/Embedding/Kingmaker_tauID/KingMaker/CROWN/analysis_configurations/tau/config_run3_v15_tau_embedding_tauid_es_sf.py:947) steht:

```python
("global", AppendProducer, [event.EvenIDFilter],
 {"exclude_samples": ["data", "embedding"], "eras": ["2024"]}),
```

Dadurch bleiben nur **gerade Ereignisnummern**, also ungefähr die Hälfte der MC-Ereignisse.

Deine [XSEC-Produktion:154](./smhtt_ul/friends/build_friend_tree.py:154) verwendet weiterhin:

```python
numberGeneratedEventsWeight = 1 / float(dataset_proc["nevents"])
```

Eine Kompensation für den Even/Odd-Split sehe ich im Histogrammgewicht nicht. **Wenn eure Ntuples mit diesem Filter produziert wurden und `nevents` die vollständige MC-Produktion zählt, wird MC ungefähr um Faktor zwei zu niedrig normiert.**

Das wäre eine sehr passende Erklärung für die niedrige DY-Vorhersage. Die tatsächliche Produktionskonfiguration und Ereignisparität müssen dafür noch bestätigt werden.

**2. Die aktuelle μτ-Embedding-Eingabeliste enthält nur Muon0**

In [Run2024_MuTauEmbedding.json](~/mnt/work/Embedding/Kingmaker_tauID/KingMaker/sample_database/nanoAOD_v15/2024/embedding/Run2024_MuTauEmbedding.json:4) stehen **182 Dateien ausschließlich unter `Muon0/MuTau`**.

Deine Daten enthalten dagegen **Muon0 und Muon1**. Das μμ-Embedding enthält ebenfalls beide.

Falls diese Eingabeliste für eure μτ-Produktion verwendet wurde, könnte auch das Embedding ungefähr zur Hälfte fehlen. **Die aktuelle Liste allein beweist noch nicht, welche Eingaben die abgeschlossene Produktion tatsächlich verwendet hat.**

Im aktuellen μτ-Triggergewicht finde ich dagegen keinen offensichtlichen zusätzlichen Halbierungsfaktor.

**3. Was für μμ ergänzt werden muss**

Nur `CHANNELS="mm"` im Starter einzutragen reicht derzeit nicht:

| Stelle | Erforderliche Ergänzung |
|---|---|
| [channel_selection.py:339](./smhtt_ul/config/shapes/channel_selection.py:339) | Im μμ-Zweig fehlt `2024`; aktuell würde er abbrechen. Für das bestehende CROWN-Matching: `pt_1>26`, `pt_2>15`, `trg_single_mu24>0.5`. |
| [process_selection.py:159](./smhtt_ul/config/shapes/process_selection.py:159) | Im MC-μμ-Zweig fehlt das 2024-Triggergewicht: `("trg_wgt_single_mu24", "trgweight")`. Aktuell entsteht `UnboundLocalError`. |
| [Embedding-μμ-Zweig:686](./smhtt_ul/config/shapes/process_selection.py:686) | Für 2024 beide Myon-ID- und Iso-Gewichte sowie `trg_wgt_single_mu24` ergänzen. Aktuell fehlen sie stillschweigend. Den bisherigen μμ-Matching-Schnitt `2 && 2` verwenden, nicht den μτ-Schnitt `4 && 5`. |

Außerdem erzwingt dein Shell-CONTROL-Block weiterhin `CHANNELS=('mt')`. Für den ersten μμ-Test würde ich deshalb **den Python-Produzenten direkt und separat aufrufen**.

**Nach diesen Ergänzungen**, aus deinem `smhtt_ul`-Ordner:

```bash
source utils/setup_root.sh

MM_BASE="/store/user/skaiser/CROWN/ntuples/tauid_2024C_mm_all_revised_v1"
OUT="output/shapes_ctrl/mm_check_2024C/m_vis.root"
mkdir -p "$(dirname "$OUT")"

python shapes/produce_shapes_tauid_es.py \
    --channels mm --era 2024 \
    --directory "${MM_BASE}/CROWNRun/" \
    --mm-friend-directory "${MM_BASE}/CROWNFriends/xsec/" \
    --vs-jet-wp Tight --vs-ele-wp VVLoose --vs-mu-wp Tight \
    --special-analysis TauID_ES \
    --control-plots --control-plot-set m_vis \
    --skip-systematic-variations \
    --validation-tag mm_check_2024C \
    --binning-tag First_try_Run3_2024C \
    --output-file "$OUT" --xrootd
```

Die XSEC-Friends müssen dabei zur **μμ-Produktion** gehören. `--control-plots` erzeugt mehrere Massenbins; ohne diesen Schalter wäre die vorgesehene μμ-Kontrollregion nur **ein Bin von 70–110 GeV**.

Anschließend:

```bash
python shapes/do_estimations.py \
    -e 2024 -i "$OUT" --do-qcd
```

Für den Daten/MC-Plot:

```bash
python3 plotting/plot_shapes_control_es_shifts.py \
    -l --era Run2024 --input "$OUT" \
    --variables m_vis --channels mm --normalize-by-bin-width \
    --tag mm_check_2024C --vs-jet-wp Tight --vs-ele-wp VVLoose
```

Für den Embedding-Vergleich kommt `--embedding` hinzu. **Vorher muss dort noch ein Plotfehler korrigiert werden:** Im [μμ-Embedding-Zweig:287](./smhtt_ul/plotting/plot_shapes_control_es_shifts.py:287) muss die QCD-Komponente `QCDEMB` heißen:

```python
bkg_processes = ["QCDEMB", "W", "EMB"]
```

Die beiden Normierungsverdachtsfälle würde ich parallel zuerst überprüfen; dafür würde ich die Luminosität nicht versuchsweise verändern.

> Ich habe das ganze mit den mt samples angepasst, es gibt jetzt alle mc samples ! we mache ich alles für mt neu ?

<details><summary>7 previous messages</summary>

> Ich prüfe deine aktuellen μτ-Einstellungen und schaue, welche Dateien für die neuen MC-Samples neu erzeugt werden müssen — einschließlich vorhandener XSEC-Friends und Validierungscaches.
>
> <details><summary>Explored 5 files, ran 2 commands</summary>
>
> <details><summary>Explored 5 files</summary>
>
> - Read `./run_xsec.sh`
> - Read `./run_binning.sh`
> - Read `./run_control.sh`
> - Read `./utils/setup_ul_samples.sh`
> - Read `./tau_id_es_measurement/emb_tau_id_sfs_ul.sh`
>
> </details>
>
> - Ran `pwd
> rg --files -g AGENTS.md -g 'run_*.sh' -g 'make_sfs_18.sh' -g 'file_names_2024C*.py' -g 'setup_ul_samples.sh'`
>
> - Ran `rg -n 'validation_tag|validation_database|validate_samples|exists|yaml|cache' ntuple_processor/booking.py
> nl -ba friends/build_friend_tree.py | sed -n '106,132p'
> nl -ba friends/build_friend_tree.py | sed -n '236,271p'
> nl -ba shapes/produce_shapes_tauid_es.py | sed -n '18,29p'
> nl -ba gof/build_binning.py | sed -n '1,44p'
> git -c safe.directory=/home/sebastian/mnt/work/Embedding/SMHTT_UL/smhtt_ul status --short --untracked-files=normal -- run_xsec.sh run_binning.sh run_control.sh config/shapes/file_names_2024C_revised.py config/shapes/process_selection.py tau_id_es_measurement/emb_tau_id_sfs_ul.sh`
>
> </details>
>
> Context compaction
>
> Source: automatic
> Status: completed
>
> Und embedding habe ich acuh angepasst
>
> Dann nehme ich MC und Embedding in den neuen Durchlauf auf. Ich prüfe noch, wie du die Dateilisten frisch einlesen lässt und ob vorhandene XSEC-Friends dabei wiederverwendet werden.
>
> <details><summary>Explored 7 files, a search, ran a command</summary>
>
> <details><summary>Explored 7 files, a search</summary>
>
> - Searched for `validation_tag|args.tag|validation-tag|file_names|output|binning_` in `build_binning.py`
> - Read `./friends/build_friend_tree.py`
> - Read `./utils/setup_ul_samples.sh`
> - Read `./run_xsec.sh`
> - Read `./run_binning.sh`
> - Read `./run_control.sh`
> - Read `./utils/setup_shapes.sh`
> - Read `./tau_id_es_measurement/emb_tau_id_sfs_ul.sh`
>
> </details>
>
> - Ran `pwd; rg --files -g AGENTS.md -g 'run_*.sh' -g '*file_names*2024*' -g 'setup_shapes.sh' -g 'setup_ul_samples.sh'`
>
> </details>
>
> <details><summary>Explored 4 files, 2 searches</summary>
>
> - Read `./ntuple_processor/booking.py`
> - Searched for `all_samples|root_files|datasets\[|dataset_config|nick|glob` in `build_friend_tree.py`
> - Read `./config/shapes/file_names_2024C_revised.py`
> - Read `./shapes/produce_shapes_tauid_es.py`
> - Read `./gof/build_binning.py`
> - Searched for `output/plots|shapes_ctrl|emb_classic|save` in `plot_shapes_control_es_shifts.py`
>
> </details>
</details>

Dann kannst du **MC und Embedding für `mt` komplett neu einlesen und die Kontrollplots neu erzeugen**. Dafür empfehle ich einen frischen Durchlauf mit neuen Ausgabenamen.

1. **Ntuple-Produktion prüfen.** In [run_xsec.sh](./smhtt_ul/run_xsec.sh:10), [run_binning.sh](./smhtt_ul/run_binning.sh:10) und [run_control.sh](./smhtt_ul/run_control.sh:11) steht aktuell:

   ```sh
   NTUPLETAG="tauid_2024C_mt_all_revised_v1"
   ```

   Wenn deine aktualisierten Ntuples weiterhin dort liegen, bleibt das so. Bei einem neuen Produktionsverzeichnis trägst du dessen Namen in allen drei Skripten ein. Neue Samplenamen müssen außerdem in der tatsächlich verwendeten [file_names_2024C_revised.py](./smhtt_ul/config/shapes/file_names_2024C_revised.py:80) stehen.

2. **In `run_binning.sh` und `run_control.sh` dieselben neuen Tags setzen:**

   ```sh
   TAG="Run3_2024C_mt_MC_EMB_v2"
   BIN_TAG="Run3_2024C_mt_MC_EMB_v2"
   ```

   Damit werden neue Validierungsdateien angelegt. Das ist wichtig: Mit dem alten Tag verwendet der Leser alte Validierungsergebnisse und kann bei hinzugekommenen Dateien abbrechen.

3. **Für vollständig neue XSEC-Friends** ändere in [setup_ul_samples.sh](./smhtt_ul/utils/setup_ul_samples.sh:8) die betreffende Zeile zu:

   ```sh
   XSEC_FRIENDS_PATH="/store/user/${USER}/CROWN/ntuples/${NTUPLETAG}/CROWNFriends/xsec_mt_v2/"
   ```

   Bestehende Friends werden sonst übersprungen. Besonders bei **ersetzten MC-Dateien unter demselben Dateinamen** genügt ein neuer `TAG` deshalb nicht. Alle drei Schritte verwenden automatisch diesen neuen Friend-Pfad. Embedding benötigt weiterhin keine XSEC-Friends.

4. **Danach nacheinander ausführen**, jeweils erst nach erfolgreichem Abschluss des vorherigen Schritts:

   ```sh
   cd /work/skaiser/Embedding/SMHTT_UL/smhtt_ul
   sh run_xsec.sh
   sh run_binning.sh
   sh run_control.sh
   ```

   `CONTROL` erzeugt die Histogramme, berechnet den QCD-Hintergrund neu und zeichnet die Plots.

Die neuen Plots liegen dann unter:

```text
output/plots/Run3_2024C_mt_MC_EMB_v2/shapes_ctrl/Tight/VVLoose/
```

Mit deinen aktuellen Einstellungen bleibt dieser Lauf **nominal**, mit `ES_UP=ES_DOWN=0.0` und `--skip-systematic-variations`.

> Skaliert  das tool die MC samples so, dass es zu der Lumi von 2024C passt ? Weil wir ja nicht ganz 2024 machen für data+embedding

<details><summary>2 previous messages</summary>

> Ich prüfe die MC-Normierung und den eingetragenen Lumi-Wert für 2024C direkt im Code.
>
> <details><summary>Explored 5 files, a search</summary>
>
> - Read `./config/shapes/process_selection.py`
> - Searched for `numberGeneratedEventsWeight|crossSectionPerEventWeight|negative_events_fraction|genWeight|def DY|def TT|def W\(|lumi\(` in `process_selection.py`
> - Read `./friends/build_friend_tree.py`
> - Read `./ntuple_processor/run.py`
> - Read `./run_control.sh`
> - Read `./config/shapes/process_selection.py`
>
> </details>
</details>

**Ja. Dein Code skaliert die MC aktuell auf 7,25 fb⁻¹ für eure 2024C-Auswahl.**

In [process_selection.py](./smhtt_ul/config/shapes/process_selection.py:58) steht:

```python
elif era == "2024":
    lumi = "7.25"  # fb^-1 für unsere 2024C-Auswahl
```

Die Funktion rechnet das in **7250 pb⁻¹** um. Dieses Lumi-Gewicht wird bei der Histogrammerzeugung in die gemeinsamen MC-Gewichte aufgenommen: [Zeile 199](./smhtt_ul/config/shapes/process_selection.py:199).

Physikalisch lautet die Normierung vereinfacht:

\[
N_\text{erwartet}=\sigma_\text{Prozess}\times
\underbrace{7250\,\mathrm{pb}^{-1}}_{\text{2024C}}
\times\text{Auswahleffizienz}.
\]

Dafür kombiniert der Code die Luminosität mit Wirkungsquerschnitt, Anzahl erzeugter Ereignisse und weiteren Ereignisgewichten. **Du kannst also die passenden 2024-MC-Samples verwenden und sie auf die kleinere Datenmenge von 2024C normieren.**

Dabei gilt:

- **MC:** erhält diese Luminositätsnormierung.
- **Daten:** werden als gemessene Ereignisse gezählt.
- **Embedding:** erhält seine Embedding- und Effizienzgewichte, keinen zusätzlichen Lumi-Faktor. Seine Datenbasis muss deshalb eure 2024C-Auswahl abdecken.

Der Wert wird **fest aus dem Code genommen**. Das Tool erkennt die Luminosität nicht automatisch am Namen `2024C`; in deinem aktuellen Aufbau bedeutet `era="2024"` ausdrücklich **7,25 fb⁻¹**.

> wieso da was ändern : **Für vollständig neue XSEC-Friends** ändere in [setup_ul_samples.sh (line 8)](./smhtt_ul/utils/setup_ul_samples.sh:8) die betreffende Zeile zu:
> ```bash
> XSEC_FRIENDS_PATH="/store/user/${USER}/CROWN/ntuples/${NTUPLETAG}/CROWNFriends/xsec_mt_v2/"
> ```
>
> Bestehende Friends werden sonst übersprungen. Besonders bei **ersetzten MC-Dateien unter demselben Dateinamen** genügt ein neuer `TAG` deshalb nicht. Alle drei Schritte verwenden automatisch diesen neuen Friend-Pfad. Embedding benötigt weiterhin keine XSEC-Friends.

**Den Pfad musst du nicht grundsätzlich ändern. Meine Empfehlung war zu pauschal.**

Der XSEC-Produzent prüft nur: **Existiert die Friend-Datei bereits?** Wenn ja, überspringt er sie. Er prüft dabei nicht, ob die zugrunde liegende MC-Datei verändert wurde.

Deshalb gibt es zwei Fälle:

- **Du hast zusätzliche MC-Samples oder Dateien ergänzt:** Lass den bisherigen Pfad `CROWNFriends/xsec/` stehen. `sh run_xsec.sh` erzeugt die fehlenden Friends.
- **Du hast vorhandene MC-Dateien unter denselben Namen neu produziert:** Die bisherigen Friends können dann veraltet sein, etwa wegen einer anderen Ereignisanzahl. Ein neuer Friend-Ordner ist eine Möglichkeit, sie vollständig neu zu erzeugen und die alten aufzubewahren.

**Nur wegen des angepassten Embeddings brauchst du den XSEC-Pfad nicht zu ändern.** Embedding verwendet diese Friends nicht.

Wenn du also lediglich fehlende MC-Samples hinzugefügt hast, bleibt:

```sh
XSEC_FRIENDS_PATH="/store/user/${USER}/CROWN/ntuples/${NTUPLETAG}/CROWNFriends/xsec/"
```

Danach:

```sh
sh run_xsec.sh
```

> Kann ich xsec ausführen ?

<details><summary>2 previous messages</summary>

> Ich prüfe kurz den aktuellen XSEC-Starter und den aufgerufenen Block.
>
> <details><summary>Ran 2 commands</summary>
>
> - Ran `nl -ba friends/build_friend_tree.py | sed -n '233,267p'; test -f /home/sebastian/mnt/work/Embedding/Kingmaker_tauID/KingMaker/sample_database/nanoAOD_v15/datasets.json && echo 'Lokale Dataset-Datenbank vorhanden'`
> - Ran `nl -ba run_xsec.sh | sed -n '1,40p'; nl -ba utils/setup_ul_samples.sh | sed -n '1,29p'; nl -ba tau_id_es_measurement/emb_tau_id_sfs_ul.sh | sed -n '95,104p'; sh -n run_xsec.sh; bash -n tau_id_es_measurement/emb_tau_id_sfs_ul.sh; bash -n utils/setup_ul_samples.sh`
>
> </details>
</details>

**Ja, der XSEC-Starter ist passend eingestellt; die Shell-Syntaxprüfung besteht.**

In [run_xsec.sh](./smhtt_ul/run_xsec.sh:10) verwendest du jetzt:

```sh
NTUPLETAG="tauid_2024C_mt_all_revised_v2"
```

Starte auf deinem Arbeitsrechner mit:

```sh
cd /work/skaiser/Embedding/SMHTT_UL/smhtt_ul
sh run_xsec.sh
```

Die Friends werden unter dieser neuen Produktion gespeichert:

```text
tauid_2024C_mt_all_revised_v2/CROWNFriends/xsec/2024/
```

**Weil du bereits eine neue Produktion `v2` verwendest, brauchst du keinen zusätzlichen Ordner `xsec_mt_v2`.** Die alten Friends aus `v1` werden dadurch ohnehin nicht verwendet. Bereits vorhandene Friends innerhalb von `v2` werden übersprungen.

> und für die histos ?

<details><summary>2 previous messages</summary>

> Ich prüfe, ob Binning und CONTROL ebenfalls auf deine neue `v2`-Produktion zeigen und die Tags zusammenpassen.
>
> <details><summary>Explored a file, a list, ran a command</summary>
>
> <details><summary>Explored a file, a list</summary>
>
> - Read `./tau_id_es_measurement/emb_tau_id_sfs_ul.sh`
> - Listed files in `gof_binning`
>
> </details>
>
> - Ran `nl -ba run_binning.sh | sed -n '8,35p'; nl -ba run_control.sh | sed -n '9,40p'; sh -n run_binning.sh; sh -n run_control.sh`
>
> </details>
</details>

**Für die Histogramme musst du noch `run_control.sh` anpassen:** Dort stehen aktuell weiterhin `v1` und `First_try`.

Ersetze in [run_control.sh](./smhtt_ul/run_control.sh:11) diese drei Zeilen durch:

```sh
NTUPLETAG="tauid_2024C_mt_all_revised_v2"
TAG="Second_try_Run3_2024C"
BIN_TAG="Second_try_Run3_2024C"
```

**`run_binning.sh` ist bereits passend eingestellt.** Nach erfolgreichem XSEC-Schritt startest du nacheinander:

```sh
sh run_binning.sh
sh run_control.sh
```

CONTROL erzeugt dann für `mt` die **nominalen Histogramme**, berechnet den QCD-Hintergrund und erstellt die Kontrollplots.

Die Histogramme liegen anschließend hier:

```text
output/shapes_ctrl/tauid_2024C_mt_all_revised_v2/2024-Second_try_Run3_2024C/Tight/VVLoose/mt/m_vis.root
```

Die Plots hier:

```text
output/plots/Second_try_Run3_2024C/shapes_ctrl/Tight/VVLoose/
```

> ich meinte für binning

**Für BINNING ist dein `run_binning.sh` bereits richtig eingestellt:**

```sh
NTUPLETAG="tauid_2024C_mt_all_revised_v2"
TAG="Second_try_Run3_2024C"
BIN_TAG="Second_try_Run3_2024C"
```

Nach erfolgreichem XSEC-Lauf startest du:

```sh
sh run_binning.sh
```

Das erzeugt für die neun angeforderten `mt`-Kategorien die Bin-Grenzen aus den ausgewählten **Datenereignissen**. MC und Embedding werden dabei ebenfalls initialisiert, bestimmen aber die Bin-Grenzen nicht.

Die Ausgabe lautet:

```text
config/gof_binning/binning_2024_mt_Second_try_Run3_2024C.yaml
```

Dafür musst du aktuell nichts weiter ändern.

> warum nicht all_categories : exec bash tau_id_es_measurement/emb_tau_id_sfs_ul.sh \
>     "$CHANNELS" \
>     "$ERA" \
>     "$NTUPLETAG" \
>     "$TAG" \
>     BINNING \
>     "$WP" \
>     "$WP_VSe" \
>     "$WP_VSmu" \
>     0.0 \
>     0.0 \
>     None_ext_up \
>     None_ext_down \
>     "$BIN_TAG" \
>     0.1

**`all_categories` wird direkt im aufgerufenen Hauptskript definiert.** Deshalb steht es nicht zusätzlich in deinem Starter.

Der Ablauf ist:

1. Dein `exec bash ... BINNING ...` startet `emb_tau_id_sfs_ul.sh`.
2. Dort steht in [Zeile 49](./smhtt_ul/tau_id_es_measurement/emb_tau_id_sfs_ul.sh:49):

   ```bash
   all_categories=("DM0" "DM1" "DM1011" \
   "DM0_PT20_40" "DM1_PT20_40" "DM1011_PT20_40" \
   "DM0_PT40_200" "DM1_PT40_200" "DM1011_PT40_200")
   ```

3. Der BINNING-Block übergibt diese Liste an Python:

   ```bash
   python3 gof/build_binning.py ... \
       --DM-categories "${all_categories[@]}"
   ```

`"${all_categories[@]}"` bedeutet: **Übergib alle Einträge der Liste als einzelne Argumente.**

Damit erzeugt dein Aufruf bereits **für alle neun Kategorien jeweils ein eigenes Binning** und speichert sie gemeinsam in einer YAML-Datei.

> was macht das : WP="Tight"
> WP_VSe="VVLoose"
> WP_VSmu="Tight"

Diese drei Einstellungen bestimmen, **welche rekonstruierten Tau-Kandidaten deine Auswahl bestehen**. Ein Working Point (WP) ist eine Schwelle auf dem jeweiligen Tau-ID-Ergebnis.

| Einstellung | Bedeutung |
|---|---|
| `WP="Tight"` | **Tight gegen Jets:** Der Kandidat muss die strenge Auswahl zur Unterscheidung von echten Taus und Jets bestehen. |
| `WP_VSe="VVLoose"` | **Very Very Loose gegen Elektronen:** Eine lockere Auswahl zur Unterdrückung von Elektronen, die wie Taus aussehen. |
| `WP_VSmu="Tight"` | **Tight gegen Myonen:** Eine strenge Auswahl zur Unterdrückung von Myonen, die wie Taus aussehen. |

**Der Tau-Kandidat muss alle drei Bedingungen gleichzeitig erfüllen.**

Strengere Schwellen entfernen mehr falsch identifizierte Kandidaten, verlieren dabei aber auch einige echte Taus.

Für deinen **Binning-Schritt** heißt das: Die Bin-Grenzen werden aus den Datenereignissen bestimmt, deren Tau-Kandidat diese drei Anforderungen und die übrigen Ereignisschnitte besteht.

> bracuh ich das bei bining ?

**Ja, in deinem aktuellen Binning-Ablauf werden diese Einstellungen verwendet.**

Sie bestimmen, **welche Tau-Kandidaten in die Berechnung der Bin-Grenzen eingehen**. Die Anzahl und Verteilung der ausgewählten Ereignisse hängt von diesen Working Points ab.

Verwende beim Binning dieselben WPs wie später bei der Histogrammerzeugung. Für deine aktuelle Auswahl lässt du deshalb stehen:

```sh
WP="Tight"
WP_VSe="VVLoose"
WP_VSmu="Tight"
```

> was sind working points

<details><summary>1 previous message</summary>

> System error
>
> Selected model is at capacity. Please try a different model.
</details>

Ein **Working Point (WP)** legt fest, **wie streng du Teilchen auswählst**.

Die Tau-ID bewertet für jeden Kandidaten, wie gut er zu einem echten hadronisch zerfallenden Tau passt. Ein Working Point setzt eine Schwelle auf diese Bewertung:

- **Loose:** lockere Schwelle. Viele echte Taus bestehen, aber auch mehr falsch erkannte Jets.
- **Medium:** mittlere Schwelle.
- **Tight:** strenge Schwelle. Weniger Jets kommen durch, dafür gehen auch einige echte Taus verloren.

**Beispiel:** Ein Kandidat kann `Loose` bestehen, aber bei `Tight` durchfallen, weil seine Tau-ID-Bewertung für die strengere Auswahl nicht ausreicht.

Bei dir werden drei getrennte Bewertungen geprüft:

```sh
WP="Tight"        # Tau oder Jet?
WP_VSe="VVLoose"  # Tau oder Elektron?
WP_VSmu="Tight"   # Tau oder Myon?
```

Du verlangst also: **Der Kandidat soll sich deutlich von Jets und Myonen unterscheiden und zusätzlich die sehr lockere Elektronen-Unterdrückung bestehen.**

> was ist die Formel für den Workingpoint bzw das tau vs jet

<details><summary>2 previous messages</summary>

> Ich schaue nach, wie der Tau-gegen-Jet-Score definiert ist und wie dein Code daraus den Working Point `Tight` auswählt.
>
> <details><summary>Explored 3 files, 3 searches, searched the web</summary>
>
> <details><summary>Explored 2 searches</summary>
>
> - Searched for `id_tau_vsJet|vs_jet_wp|DeepTau` in `channel_selection.py`
> - Searched for `DeepTau.*VSjet|VSjet|vsJet` in `taus.py`
>
> </details>
>
> Searched the web for `site.arxiv.org DeepTau D tau vs jet P tau P jet discriminator 2201.08458 ...`
>
> <details><summary>Explored 3 files, a search</summary>
>
> - Searched for `id_tau_vsJet|vs_jet_wp` in `channel_selection.py`
> - Read `./config/shapes/channel_selection.py`
> - Read `./analysis_configurations/tau/producers/taus.py`
> - Read `./analysis_configurations/tau/config_run3_v15_tau_embedding_tauid_es_sf.py`
>
> </details>
>
> Searched the web for `https://arxiv.org/pdf/2201.08458`
>
> Searched the web for `'Pτ'`
>
> </details>
</details>

**Der Tau-gegen-Jet-Score und der Working Point sind zwei Schritte.**

**1. DeepTau berechnet einen Score:**

\[
\boxed{D_{\mathrm{jet}}=\frac{P_\tau}{P_\tau+P_{\mathrm{jet}}}}
\]

Dabei sind \(P_\tau\) und \(P_{\mathrm{jet}}\) die vom neuronalen Netzwerk geschätzten Wahrscheinlichkeiten für die Klassen „echter hadronischer Tau“ und „Quark-/Gluon-Jet“. Ein größerer Score spricht stärker für einen Tau. Die Formel steht in der [CMS-Veröffentlichung, Gleichung 2](https://arxiv.org/pdf/2201.08458#page=13).

Beispiel:

\[
P_\tau=0{,}8,\quad P_{\mathrm{jet}}=0{,}1
\quad\Rightarrow\quad D_{\mathrm{jet}}\approx0{,}89.
\]

**2. Der Working Point verlangt eine Schwelle auf diesem Score:**

\[
\boxed{\text{Tight bestanden, wenn }D_{\mathrm{jet}}>t_{\mathrm{Tight}}}
\]

`Tight` bezeichnet also eine festgelegte Schwelle \(t_{\mathrm{Tight}}\) für die verwendete DeepTau-Version. Strengere Working Points verlangen höhere Scores.

**In deinem Code ist diese Entscheidung bereits vorbereitet.** In [channel_selection.py](./smhtt_ul/config/shapes/channel_selection.py:292) wird bei `WP="Tight"` geprüft:

```cpp
id_tau_vsJet_Tight_2 > 0.5
```

Diese Ntuple-Variable enthält bereits:

- `1`: Tight bestanden.
- `0`: Tight nicht bestanden.

**Die `0.5` ist deshalb keine DeepTau-Score-Schwelle.** Sie wählt lediglich die bereits gespeicherte Entscheidung `1` aus.

> warum nicht über == 1 ?

**`== 1` würde hier genauso funktionieren**, weil CROWN diese Variable als `0` oder `1` speichert:

```cpp
id_tau_vsJet_Tight_2 == 1
```

und

```cpp
id_tau_vsJet_Tight_2 > 0.5
```

wählen damit exakt dieselben Ereignisse aus.

`> 0.5` ist hier einfach die verwendete Schreibweise für „Flag ist gesetzt“. **Es gibt in diesem Fall keinen physikalischen Unterschied.** Du kannst die bestehende Schreibweise stehen lassen.

> und was jetzt mit control ?

<details><summary>2 previous messages</summary>

> Ich prüfe kurz, ob CONTROL inzwischen auf `v2` und das neue Binning eingestellt ist.
>
> <details><summary>Explored a file, ran a command</summary>
>
> <details><summary>Explored a file</summary>
>
> - Read `./tau_id_es_measurement/emb_tau_id_sfs_ul.sh`
>
> </details>
>
> - Ran `nl -ba run_control.sh | sed -n '9,19p'; nl -ba run_binning.sh | sed -n '8,15p'; sh -n run_control.sh; if [ -f config/gof_binning/binning_2024_mt_Second_try_Run3_2024C.yaml ]; then ls -l config/gof_binning/binning_2024_mt_Second_try_Run3_2024C.yaml; fi`
>
> </details>
</details>

**Das neue Binning ist vorhanden. Für CONTROL musst du noch die drei alten Einstellungen in [run_control.sh](./smhtt_ul/run_control.sh:11) ersetzen:**

```sh
NTUPLETAG="tauid_2024C_mt_all_revised_v2"
TAG="Second_try_Run3_2024C"
BIN_TAG="Second_try_Run3_2024C"
```

Die Working Points passen bereits zum neuen Binning und bleiben stehen:

```sh
WP="Tight"
WP_VSe="VVLoose"
WP_VSmu="Tight"
```

Nach erfolgreichem XSEC-Lauf startest du:

```sh
sh run_control.sh
```

Damit werden für `mt` die **nominalen Histogramme**, die QCD-Hintergrundschätzung und die Kontrollplots neu erzeugt.

Die Plots findest du anschließend hier:

```text
output/plots/Second_try_Run3_2024C/shapes_ctrl/Tight/VVLoose/
```

> und wo sehe ich dass nur nominal

**An zwei Stellen:**

1. In [emb_tau_id_sfs_ul.sh, Zeile 152](./smhtt_ul/tau_id_es_measurement/emb_tau_id_sfs_ul.sh:152) steht im CONTROL-Aufruf:

   ```sh
   --skip-systematic-variations \
   ```

   Das schaltet die zusätzlichen systematischen Variationen bei der Histogrammproduktion aus.

2. In [run_control.sh, Zeile 17](./smhtt_ul/run_control.sh:17) steht:

   ```sh
   ES_UP="0.0"
   ES_DOWN="0.0"
   ```

   Damit wird außerdem nur der **unverschobene Tau-Energiepunkt** erzeugt, ohne ES-Scan.

Zusammen ergeben diese Einstellungen deine **nominale Shape-Produktion**. Die normalen Ereignisgewichte, etwa MC-Luminosität und Triggergewichte, werden dabei weiterhin angewandt.

> was passiert wenn ich die flag zu den systematischen Variationen weglasse ? Was macht der Code dann und was erstellt er ?

<details><summary>2 previous messages</summary>

> Ich prüfe, welche zusätzlichen Histogramme der Code ohne `--skip-systematic-variations` bucht und ob die angeforderten Variationen zu deinen 2024-Ntuples passen.
>
> <details><summary>Explored 11 files, 5 searches</summary>
>
> - Searched for `skip-systematic|skip_systematic|def _book_histogram|def book|RunManager|write|save|simulatedProcsDS|embS|jetFakesDS|special_analysis` in `produce_shapes_tauid_es.py`
> - Read `./shapes/produce_shapes_tauid_es.py`
> - Searched for `^\w|ReplaceVariable|ReplaceWeight|SquareAndRemoveWeight` in `variations.py`
> - Read `./ntuple_processor/variations.py`
> - Read `./run_control.sh`
> - Searched for `puweight|CMS_pileup|PileUp|CMS_scale_j_Total|jesUncTotal|^quantities_per_vars` in `2024_mt_DY.yaml`
> - Read `./plotting/plot_shapes_control_es_shifts.py`
> - Read `./shapes/utils.py`
> - Read `./config/shapes/variations.py`
> - Read `./shapes/produce_shapes_tauid_es.py`
> - Searched for `def book_histograms|def .*name|#|Era|Nominal` in `utils.py`
> - Read `./config/shapes/variations.py`
> - Read `./shapes/utils.py`
> - Read `./ntuple_processor/booking.py`
> - Searched for `Nominal|nuisance|systematic|uncert|CMS_` in `plot_shapes_control_es_shifts.py`
> - Read `./tau_id_es_measurement/emb_tau_id_sfs_ul.sh`
>
> </details>
</details>

**Ohne `--skip-systematic-variations` versucht der Code, zusätzlich zum nominalen Ergebnis systematisch veränderte Histogramme zu erzeugen.** In deinem aktuellen 2024-Ablauf würde er dabei allerdings wegen unpassender Variationsnamen abbrechen.

Der vorgesehene Ablauf ist:

1. **Nominale Histogramme erzeugen:** mit den normalen Ereignisgewichten und rekonstruierten Größen.
2. **Zusätzliche Varianten berechnen:** beispielsweise mit verändertem Pileup-Gewicht, veränderter Jet-Energieskala oder verändertem Triggergewicht. Die Buchungen beginnen in [produce_shapes_tauid_es.py, Zeile 715](./smhtt_ul/shapes/produce_shapes_tauid_es.py:715).
3. **Alles in derselben `m_vis.root` speichern:** pro betroffenem Prozess und Kategorie zusätzlich die jeweiligen `Up`- und `Down`-Histogramme.

Physikalisch zeigen diese Varianten: **Wie ändern sich Ereigniszahl und Verteilungsform, wenn eine Kalibrierung oder Effizienz innerhalb ihrer Unsicherheit verändert wird?** Diese Histogramme können später als Unsicherheitsvorlagen im Fit dienen.

Beispielsweise entsteht schematisch:

```text
Nominales m_vis-Histogramm
m_vis mit Pileup-Up-Gewicht
m_vis mit Pileup-Down-Gewicht
```

**Das aktuelle Problem bei dir:** In [variations.py](./smhtt_ul/config/shapes/variations.py:495) verlangt der Code beispielsweise:

```text
jesUncTotalUp
```

Deine neue [2024-Validierungsdatei](./smhtt_ul/validation_database/Second_try_Run3_2024C/2024_mt_DY.yaml:10770) enthält dafür:

```text
CMS_scale_j_TotalUp
```

Bei einem fehlenden Namen wirft [ReplaceVariable](./smhtt_ul/ntuple_processor/variations.py:74) einen `NameError`. Es gibt keine automatische Namenszuordnung.

Zwei Dinge bleiben getrennt: `ES_UP=ES_DOWN=0.0` begrenzt weiterhin den **Embedding-ES-Scan auf den nominalen Punkt**. Und zusätzliche Systematik-Histogramme würden noch keine zusätzlichen Kontrollplots erzeugen — dein aktueller Plot-Aufruf zeichnet weiterhin nominal.

> Hilft dir diese Anchricht von Sofia : Hi Sebastian, I don't have a map of the changes and I didn't update smhtt_ul at all. My suggestion is to go to the code before I renamed the shifts (something like [this]\(https\://github.com/KIT-CMS/TauAnalysis-CROWN/tree/8a600158620dc6fceea3351776d17c32241771a0)) and try to map it now, but ideally we should get rid of the old names everywhere. On the tau SF measurement, I'd suggest you to follow what is done by the TAU POG in terms of granularity following the recipes for 2025 at https\://tau-wiki.docs.cern.ch/Corrections/ and https\://cms-analysis-corrections.docs.cern.ch/corrections/TAU/Run3-25Prompt-Summer24-NanoAODv15/2026-08-05/, since this is the scheme they (seem) to be settled on for Run 3 and it would be painful to have a different scheme for embedding, unless there is good motivation to deviate. [This]\(https\://github.com/cms-tau-pog/TauFW) is the official framework they use to measure SF if you didn't see it yet, it might be worth to have a look but I don't know more than this. In case, I can put you in contact with someone who is doing the measurements for Run 3 who will know more.

<details><summary>4 previous messages</summary>

> Ja, das hilft: Sofia trennt die Umbenennung der Systematiken von der Aufteilung der Tau-SF-Messung. Ich schaue mir ihre Referenzen an, um zu prüfen, was davon für eure 2024C-Messung relevant ist.
>
> <details><summary>Explored 3 files, 2 searches, searched the web</summary>
>
> <details><summary>Explored 3 files</summary>
>
> - Read `./config/shapes/tauid_measurement_binning.py`
> - Read `./tau_id_es_measurement/emb_tau_id_sfs_ul.sh`
> - Read `./config/shapes/variations.py`
>
> </details>
>
> Searched the web for `https://github.com/KIT-CMS/TauAnalysis-CROWN/tree/8a600158620dc6fceea3351776d17c32241771a0`
>
> Searched the web for `site.tau-wiki.docs.cern.ch/Corrections/ 2025 tau ID granularity ...`
>
> <details><summary>Explored 2 searches</summary>
>
> - Searched for `^    CMS_scale_t_DM0.*Up:` in `2024_mt_DY.yaml`
> - Searched for `CMS_scale_t_|CMS_eff_t_|tauEsDM0|vsJetTauDM0|CMS_pileup|PileUpUp` in `variations.py`
>
> </details>
>
> </details>
>
> Sofias alter Commit ist lokal vorhanden. Dort waren die 2024-Tau-ES-Variationen bereits nach Zerfallsmodus und Tau-\(p_T\) aufgeteilt. Wir brauchen deshalb neben der Namenszuordnung auch einen Abgleich der Aufteilung und der Korrelationen im Fit.
>
> <details><summary>Explored a search, ran a command</summary>
>
> <details><summary>Explored a search</summary>
>
> - Searched for `^    CMS_scale_t_DM0.*Up:` in `2024_mt_DY.yaml`
>
> </details>
>
> - Ran `nl -ba variations.py | sed -n '65,91p'; nl -ba variations.py | sed -n '347,380p'; nl -ba variations.py | sed -n '595,610p'; git -c safe.directory=/home/sebastian/mnt/work/Embedding/Kingmaker_tauID/KingMaker/CROWN/analysis_configurations/tau show 8a600158620dc6fceea3351776d17c32241771a0:config.py | sed -n '2512,2536p'`
>
> </details>
</details>

**Ja. Sofia gibt uns eine konkrete Referenz für die Namenszuordnung und einen wichtigen Hinweis für die endgültige Messaufteilung.**

Ich habe ihren alten Commit lokal mit eurer aktuellen CROWN-Konfiguration verglichen. Daraus ergeben sich beispielsweise:

| Alter Name | Neuer Name für 2024 |
|---|---|
| `PileUpUp` | `CMS_pileup_2024Up` |
| `jesUncTotalUp` | `CMS_scale_j_TotalUp` |
| `tauEsDM0pT20to40Up` | `CMS_scale_t_DM0_genTau_pT20to40_2024Up` |

Die entsprechenden Definitionen standen damals noch in `config.py` und `jet_variations.py`; heute stehen sie in eurer [CROWN-variations.py](~/mnt/work/Embedding/Kingmaker_tauID/KingMaker/CROWN/analysis_configurations/tau/variations.py:373).

**Bei den Tau-Systematiken reicht allerdings nicht überall eine reine Umbenennung.** Bereits Sofias alter 2024-Code unterscheidet die Tau-Energieskala nach:

- Zerfallsmodus: **DM0, DM1, DM10, DM11**.
- Tau-\(p_T\): **20–40, 40–60 und über 60 GeV**.

Dein bisheriger SMHTT-Code fordert teilweise nur `tauEsDM0Up` an. Dafür gibt es mehrere getrennte Variationen. Wir müssen entscheiden, welche Unsicherheiten unabhängig voneinander behandelt werden sollen.

Mit **„Granularität der SF-Messung“** meint Sofia: In welchen Bereichen bestimmt ihr jeweils einen eigenen Scale Factor beziehungsweise eine eigene Energieskala? Das betrifft eure Kategorien wie `DM1011_PT40_200`. Es geht dabei um die **Messbereiche**, getrennt von den `m_vis`-Bins innerhalb eines Histogramms.

Für euch folgt daraus:

1. **Die nominalen Kontrollplots kannst du weiterhin erzeugen**, um Normierung und Selektion zu prüfen.
2. Für die Systematikproduktion müssen wir die vorhandenen CROWN-Variationen gezielt den SMHTT-Buchungen und später den Datacards zuordnen.
3. Vor der endgültigen SF-Messung solltet ihr mit Jan die Messbereiche und Unsicherheitskorrelationen anhand der POG-Empfehlung festlegen. [TauFW](https://github.com/cms-tau-pog/TauFW) können wir dafür als Referenz für den Mess- und Fit-Aufbau heranziehen.

Die beiden verlinkten CERN-Rezeptseiten konnte ich hier nicht öffnen. **Ihre genauen aktuellen Vorgaben zur Granularität habe ich deshalb noch nicht verifiziert.** Sofias Vorschlag betrifft das Schema; daraus folgt nicht automatisch, dass ihr 2025-SF-Werte auf eure 2024C-Daten anwenden sollt.

> was ist mit den anderen Links ?

<details><summary>5 previous messages</summary>

> Ich gehe die vier Links einzeln durch und sage dir jeweils, wofür sie uns helfen und was ich tatsächlich einsehen kann.
>
> <details><summary>Searched the web</summary>
>
> Searched the web for `https://tau-wiki.docs.cern.ch/Corrections/`
>
> </details>
>
> <details><summary>Ran 4 commands</summary>
>
> - Ran `curl -L --max-time 20 -sS -o /tmp/taufw_fitter_readme.md -w 'HTTP %{http_code}\nZiel: %{url_effective}\n' 'https://raw.githubusercontent.com/cms-tau-pog/TauFW/master/Fitter/README.md'`
> - Ran `curl -L --max-time 20 -sS -o /tmp/tau_2025_recipe.html -w 'HTTP %{http_code}\nZiel: %{url_effective}\n' 'https://cms-analysis-corrections.docs.cern.ch/corrections/TAU/Run3-25Prompt-Summer24-NanoAODv15/2026-08-05/'`
> - Ran `curl -L --max-time 20 -sS -o /tmp/tau_wiki_corrections.html -w 'HTTP %{http_code}\nZiel: %{url_effective}\n' 'https://tau-wiki.docs.cern.ch/Corrections/'`
> - Ran `curl -L --max-time 15 -sS -o /tmp/tau_wiki_corrections.html -w 'HTTP %{http_code}\nZiel: %{url_effective}\n' 'https://tau-wiki.docs.cern.ch/Corrections/' --next -L --max-time 15 -sS -o /tmp/tau_2025_recipe.html -w 'HTTP %{http_code}\nZiel: %{url_effective}\n' 'https://cms-analysis-corrections.docs.cern.ch/corrections/TAU/Run3-25Prompt-Summer24-NanoAODv15/2026-08-05/' --next -L --max-time 15 -sS -o /tmp/taufw_fitter_readme.md -w 'HTTP %{http_code}\nZiel: %{url_effective}\n' 'https://raw.githubusercontent.com/cms-tau-pog/TauFW/master/Fitter/README.md'`
>
> </details>
>
> Die beiden CERN-Seiten leiten auf den CERN-Login um; ihre Inhalte kann ich ohne angemeldete Sitzung nicht lesen. Das TauFW-Fitter-README ist dagegen direkt abrufbar. Ich prüfe dort noch die beschriebenen Messabläufe.
>
> <details><summary>Explored 3 files, a search, ran a command</summary>
>
> <details><summary>Explored a file, a search</summary>
>
> - Read `/tmp/taufw_fitter_readme.md`
> - Searched for `<title>|Sign in|Log in|CERN` in `tau_wiki_corrections.html`
>
> </details>
>
> - Ran `curl -L --max-time 15 -sS -o /tmp/taufw_taues_id_readme.md -w 'TauES_ID: HTTP %{http_code}\n' 'https://raw.githubusercontent.com/cms-tau-pog/TauFW/master/Fitter/TauES_ID/README.md' --next -L --max-time 15 -sS -o /tmp/taufw_taues_readme.md -w 'TauES: HTTP %{http_code}\n' 'https://raw.githubusercontent.com/cms-tau-pog/TauFW/master/Fitter/TauES/README.md'`
>
> <details><summary>Explored 2 files</summary>
>
> - Read `/tmp/taufw_taues_id_readme.md`
> - Read `/tmp/taufw_taues_readme.md`
>
> </details>
>
> </details>
</details>

**Die anderen Links helfen vor allem dabei, die endgültige Messung aufzubauen. Ich habe sie jetzt auch direkt abgerufen:**

| Link | Wofür er uns hilft | Zugriff |
|---|---|---|
| [Alter CROWN-Commit](https://github.com/KIT-CMS/TauAnalysis-CROWN/tree/8a600158620dc6fceea3351776d17c32241771a0) | Alte und neue Systematiknamen zuordnen. | Lokal geprüft. |
| [TAU-Wiki: Corrections](https://tau-wiki.docs.cern.ch/Corrections/) | Sofia nennt diese Seite als Einstieg in die POG-Korrekturempfehlungen. | Leitet auf den CERN-Login um. |
| [Konkretes 2025-Korrekturrezept](https://cms-analysis-corrections.docs.cern.ch/corrections/TAU/Run3-25Prompt-Summer24-NanoAODv15/2026-08-05/) | Laut Sofia die Referenz für das gewünschte Run-3-Schema. | Ebenfalls CERN-Login; Inhalte noch nicht geprüft. |
| [TauFW](https://github.com/cms-tau-pog/TauFW) | Konkrete Implementierung von Histogrammen, Systematiken und Fits. | Öffentlich lesbar. |

**Im TauFW habe ich inzwischen eine besonders passende Anleitung gefunden:** den [kombinierten TauID-/TauES-Fit](https://github.com/cms-tau-pog/TauFW/blob/master/Fitter/TauES_ID/README.md).

Dort werden ausdrücklich getrennt konfiguriert:

- `regions`: Ereigniskategorien für den Fit.
- `tesRegions`: Bereiche mit jeweils eigener Tau-Energieskala.
- `tid_SFRegions`: Bereiche mit jeweils eigenem TauID-SF.
- `systematics`: Unsicherheiten und betroffene Prozesse.

Außerdem beschreibt die Anleitung einen **zusätzlichen μμ-Kontrollkanal**, um die DY-Normierung im gemeinsamen Fit einzuschränken. Das ist für Jans Vorschlag besonders relevant. Die gezeigten Beispiele betreffen allerdings überwiegend 2022/2023; daraus lässt sich noch keine verbindliche 2025-Aufteilung ableiten. [TauFW-Anleitung](https://github.com/cms-tau-pog/TauFW/blob/master/Fitter/TauES_ID/README.md)

**Uns fehlen also hauptsächlich die Inhalte der beiden CERN-Seiten.** Wenn du dort angemeldet bist, sind für uns die Abschnitte zu **TauID/TES, \(p_T\)- und DM-Aufteilung sowie Unsicherheitskorrelationen** entscheidend. Damit können wir eure geplante Embedding-Messung konkret mit dem von Sofia empfohlenen Schema vergleichen.

> Jetzt bist du angemeldet wenn du nsie nochmal aufrufst

> Jetzt bist du angemeldet wenn du nsie nochmal aufrufst

<details><summary>2 previous messages</summary>

> Ich rufe die beiden CERN-Seiten erneut auf und prüfe, ob die Anmeldung auch für meinen Zugriff gilt.
>
> <details><summary>Called 2 tools, searched the web</summary>
>
> Searched the web for `https://tau-wiki.docs.cern.ch/Corrections/`
>
> MCP tool call
>
> codex_apps.codex_document_control.list_document_sessions
>
> ```json
> {}
> ```
>
> ```text
> Action completed.
> ```
>
> ```json
> {
>   "meta": null,
>   "content": [
>     {
>       "type": "text",
>       "text": "No connected Codex document sessions were found.",
>       "annotations": null,
>       "meta": null
>     }
>   ],
>   "structuredContent": {
>     "executors": []
>   },
>   "isError": false
> }
> ```
>
> MCP tool call
>
> codex_apps.search_service.web_run
>
> ```json
> {
>   "open": [
>     {
>       "ref_id": "https://tau-wiki.docs.cern.ch/Corrections/"
>     },
>     {
>       "ref_id": "https://cms-analysis-corrections.docs.cern.ch/corrections/TAU/Run3-25Prompt-Summer24-NanoAODv15/2026-08-05/"
>     }
>   ],
>   "response_length": "long"
> }
> ```
>
> ```text
> Internal Error ()
> 【turn547038view0】 [wordlim: 200] Source: open({"ref_id":"https://tau-wiki.docs.cern.ch/Corrections/","lineno":null}); Total lines: 1
> L0: URL https://tau-wiki.docs.cern.ch/Corrections/ is not accessible via this tool.
>
> --------------------------------------------------------------------------------
> Internal Error ()
> 【turn547038view1】 [wordlim: 200] Source: open({"ref_id":"https://cms-analysis-corrections.docs.cern.ch/corrections/TAU/Run3-25Prompt-Summer24-NanoAODv15/2026-08-05/","lineno":null}); Total lines: 1
> L0: URL https://cms-analysis-corrections.docs.cern.ch/corrections/TAU/Run3-25Prompt-Summer24-NanoAODv15/2026-08-05/ is not accessible via this tool.
> ```
>
> </details>
</details>

Ich habe beide Links erneut aufgerufen. **Meine Zugriffswerkzeuge können die Seiten weiterhin nicht lesen.** Deine Browser-Anmeldung wird offenbar nicht an diese Werkzeuge weitergegeben.

Kopiere bitte die relevanten Abschnitte zu **DeepTau/TauID, Tau-Energieskala, \(p_T\)- und DM-Aufteilung sowie Unsicherheiten** hier hinein. Alternativ kannst du die Seiten als PDF im Projektordner speichern; dann kann ich sie lesen und mit eurem Code vergleichen.

> das war die Nachricht

> :Hilft dir diese Anchricht von Sofia : Hi Sebastian, I don't have a map of the changes and I didn't update smhtt_ul at all. My suggestion is to go to the code before I renamed the shifts (something like [this]\(https\://github.com/KIT-CMS/TauAnalysis-CROWN/tree/8a600158620dc6fceea3351776d17c32241771a0)) and try to map it now, but ideally we should get rid of the old names everywhere. On the tau SF measurement, I'd suggest you to follow what is done by the TAU POG in terms of granularity following the recipes for 2025 at https\://tau-wiki.docs.cern.ch/Corrections/ and https\://cms-analysis-corrections.docs.cern.ch/corrections/TAU/Run3-25Prompt-Summer24-NanoAODv15/2026-08-05/, since this is the scheme they (seem) to be settled on for Run 3 and it would be painful to have a different scheme for embedding, unless there is good motivation to deviate. [This]\(https\://github.com/cms-tau-pog/TauFW) is the official framework they use to measure SF if you didn't see it yet, it might be worth to have a look but I don't know more than this. In case, I can put you in contact with someone who is doing the measurements for Run 3 who will know more.

Ja, ich beziehe mich auf **genau diese Nachricht**. Sofia empfiehlt darin zwei getrennte Arbeiten:

1. **Die Systematiknamen technisch anpassen.**
   Sie hat CROWN umgestellt, aber `smhtt_ul` nicht angepasst. Ihr alter Commit hilft uns, die bisherigen Namen den neuen Namen zuzuordnen. Anschließend müssen Histogrammproduktion und Datacards dieselben neuen Namen verwenden.

2. **Die Aufteilung der endgültigen Messung mit der TAU POG abstimmen.**
   Mit „granularity“ meint sie beispielsweise:
   - Für welche Tau-\(p_T\)-Bereiche wird jeweils ein eigener SF gemessen?
   - Werden DM10 und DM11 getrennt behandelt?
   - Welche Unsicherheiten sind zwischen Bereichen korreliert?

   Für eure **2024C-Messung** empfiehlt sie, sich am Schema der 2025-Rezepte zu orientieren. Die konkreten Bin-Grenzen nennt sie in ihrer Nachricht allerdings nicht.

**TauFW ist dabei eine Referenz für den Messablauf.** Aus ihrer Nachricht folgt keine Verpflichtung, euer gesamtes Framework zu wechseln.

Für deinen aktuellen Stand bedeutet das: **Die nominalen Kontrollplots kannst du weiter prüfen.** Vor der vollständigen Systematikproduktion brauchen wir die passende Namenszuordnung; vor den endgültigen Fits zusätzlich die abgestimmte Messaufteilung. Sofias Kontakt zu den Run-3-Messenden wäre besonders hilfreich, um diese Aufteilung und die Korrelationen verbindlich zu klären.

> Ja dann wichtige Frage, haben wir in unserem CROWN setup schon die neuen Namen ? Ist ihr verlinkter Commit woe sie alles umbenannt hat bei uns enthalten ? Und schreiben wir die ganzen branches in unserer run3 tau ID config in CROWn raus ?

<details><summary>6 previous messages</summary>

> Ich prüfe das in eurem lokalen CROWN: welche Umbenennungs-Commits enthalten sind, welche Shifts eure TauID-Konfiguration aktiviert und welche Branches in den Validierungsdateien der neuen Produktion auftauchen.
>
> <details><summary>Explored 2 files, 2 searches, a list</summary>
>
> - Searched for `variations|add_shift|shifts|add_outputs|output|TauID|tau_id_algorithm|get_shift` in `config_run3_v15_tau_embedding_tauid_es_sf.py`
> - Read `./variations.py`
> - Listed files in `Second_try_Run3_2024C`
> - Read `./ntuple_processor/booking.py`
> - Searched for `config_run3_v15_tau_embedding_tauid_es_sf|tauid_2024C_mt_all_revised_v2|shifts:|shift:|all_shifts` in `.`
>
> </details>
>
> <details><summary>Ran a command</summary>
>
> - Ran `python3 - <<'PY'
> from pathlib import Path
> base=Path('.')
> print('\n'.join(sorted(p.name for p in base.iterdir())))
> for directory in ['config','configs','logs','production']:
>  p=base/directory
>  if p.is_dir():
>   print(directory, ':', ', '.join(sorted(x.name for x in p.iterdir())[:45]))
> PY`
>
> </details>
>
> <details><summary>Explored a file, a search, ran a command</summary>
>
> - Ran `python3 - <<'PY'
> from pathlib import Path
> import yaml
> base=Path('validation_database/Second_try_Run3_2024C')
> for sample in ['DY','TT','ST','VV','W','EMB','data']:
>  p=base/f'2024_mt_{sample}.yaml'
>  d=yaml.safe_load(p.read_text())
>  native=d.get('quantities_per_vars',{})
>  if len(native)==1 and isinstance(next(iter(native.values()),None),dict):
>   native=next(iter(native.values()))
>  vs=d.get('varset',set())
>  paths=list(d.get('files',{}))
>  print(sample, 'shifts=',len(native),'branches=',len(vs),'files=',len(paths),'with_differences=',sum(bool(v.get('difference')) for v in d.get('files',{}).values()))
>  print('first_input=',paths[0] if paths else None)
>  for shift in ['CMS_pileup_2024Up','CMS_scale_j_TotalUp','CMS_scale_t_DM0_genTau_pT20to40_2024Up','CMS_eff_t_DeepTau2018v2p5_VSjet_DM0_pT20to40_2024Up','CMS_eff_m_trigger_2024Up']:
>   if shift in native:
>    quants=native[shift]
>    print(shift, 'quantities=',len(quants),'examples=',quants[:5])
>  print('legacy_shifts=',[s for s in native if s.startswith(('PileUp','jesUnc','tauEsDM','vsJetTau'))])
>  if sample=='EMB': print('EMB_shift_examples=',list(native)[:10])
> PY`
>
> <details><summary>Explored a file, a search</summary>
>
> - Searched for `shifts|config_run3|tauid_2024C_mt_all_revised_v2|--config` in `MT_PRODUKTION_STATUS.md`
> - Read `./CROWN/analysis_configurations/tau/config_run3_v15_tau_embedding_tauid_es_sf.py`
>
> </details>
>
> </details>
>
> Die neuen Namen und die eigentlichen Umbenennungs-Commits sind bei euch enthalten. Auch die Validierungsdateien der `v2`-Produktion bestätigen neue Branch-Namen: Für jede MC-Gruppe sind 156 Shift-Namen erfasst. Ich gleiche noch die TauID- und Tau-ES-Aufteilung mit der aktivierten Konfiguration ab.
>
> <details><summary>Explored 5 files, a search, ran a command</summary>
>
> <details><summary>Explored 5 files, a search</summary>
>
> - Read `./variations.py`
> - Read `~/mnt/work/Embedding/Kingmaker_tauID/KingMaker/CROWN/code_generation/configuration.py`
> - Read `~/mnt/work/Embedding/Kingmaker_tauID/KingMaker/CROWN/code_generation/code_generation.py`
> - Read `~/mnt/work/Embedding/Kingmaker_tauID/KingMaker/CROWN/code_generation/quantity.py`
> - Searched for `puweight__CMS_pileup_2024Up|mt_1__CMS_scale_j_TotalUp|m_vis__CMS_scale_t_DM0_genTau_pT20to40_2024Up|id_wgt_tau_vsJet_Tight_2__CMS_eff_t_DeepTau2018v2p5_VSjet_DM0_pT20to40_2024Up|^quantities_per_vars:|^varset:|^    EMBtauESshift_0p1:` in `2024_mt_DY.yaml`
> - Read `./config/shapes/variations.py`
>
> </details>
>
> - Ran `python3 -u - <<'PY'
> from pathlib import Path
> import yaml
> p=Path('validation_database/Second_try_Run3_2024C/2024_mt_DY.yaml')
> d=yaml.safe_load(p.read_text())
> native=d['quantities_per_vars']
> if 'ntuple' in native: native=native['ntuple']
> if len(native)==1 and isinstance(next(iter(native.values())),dict): native=next(iter(native.values()))
> expected={f'CMS_scale_t_DM{dm}_genTau_pT{pt}_2024{direction}' for dm in [0,1,10,11] for pt in ['20to40','40to60','60toInf'] for direction in ['Up','Down']}
> expected_id={f'CMS_eff_t_DeepTau2018v2p5_VSjet_DM{dm}_pT{pt}_2024{direction}' for dm in [0,1,10,11] for pt in ['20to40','40to60','60toInf'] for direction in ['Up','Down']}
> print('TES genuineTau:',len(expected),'missing:',sorted(expected-set(native)))
> print('TauID VSjet:',len(expected_id),'missing:',sorted(expected_id-set(native)))
> for branch in ['puweight__CMS_pileup_2024Up','mt_1__CMS_scale_j_TotalUp','m_vis__CMS_scale_t_DM0_genTau_pT20to40_2024Up','id_wgt_tau_vsJet_Tight_2__CMS_eff_t_DeepTau2018v2p5_VSjet_DM0_pT20to40_2024Up']:
>  print('branch present:',branch,branch in d['varset'])
> print('non_CMS_names=',[x for x in native if not x.startswith('CMS_')])
> print('grouped_names=')
> for prefix in ['CMS_eff_m','CMS_scale_m','CMS_fake_t','CMS_scale_t','CMS_eff_t','CMS_pileup','CMS_scale_j','CMS_res_j']:
>  print(prefix,len([x for x in native if x.startswith(prefix)]))
> PY`
>
> </details>
</details>

**Ja: Die neuen Namen sind in eurem lokalen CROWN enthalten, die Umbenennungs-Commits gehören zu eurer Historie, und die neuen Branches stehen bereits in den Validierungsdaten der `v2`-Ntuples.** Ich habe alle drei Ebenen geprüft.

**1. Welcher Code ist bei euch enthalten?**

Euer TauAnalysis-Checkout steht auf:

```text
Branch: SFs_tauID_dev_v15_CW_SK
HEAD:   142ea1e — Bugfix MC 2024
```

Sofias verlinkter Commit `8a600158…` ist darin enthalten. **Dieser Commit liegt vor der Umbenennung**, wie sie in ihrer Nachricht schreibt.

Auch die späteren Umbenennungs-Commits sind nachweislich enthalten:

- `6649084`: Jet-Systematiknamen umgestellt.
- `bdeeb22`: Era-Zuordnung der Systematiknamen angepasst.
- `696132b`: CMS-Namensumstellungen übernommen beziehungsweise wiederhergestellt.

**2. Verwendet eure TauID-Konfiguration diese neuen Definitionen?**

Ja. Eure [config_run3_v15_tau_embedding_tauid_es_sf.py](~/mnt/work/Embedding/Kingmaker_tauID/KingMaker/CROWN/analysis_configurations/tau/config_run3_v15_tau_embedding_tauid_es_sf.py:1045) ruft die aktuelle Funktion `add_Variations(...)` auf.

Für 2024 aktiviert sie außerdem die neuen TauID- und Tau-ES-Produzenten. Ihre Ausgaben sind in der [Ausgabeliste für `mt`](~/mnt/work/Embedding/Kingmaker_tauID/KingMaker/CROWN/analysis_configurations/tau/config_run3_v15_tau_embedding_tauid_es_sf.py:1006) enthalten. CROWN ergänzt die verschobenen Branches automatisch für die ausgewählten Shifts.

**3. Sind die Branches tatsächlich in eurer Produktion vorhanden?**

Die [Validierung der `v2`-DY-Ntuples](./smhtt_ul/validation_database/Second_try_Run3_2024C/2024_mt_DY.yaml:14514) enthält beispielsweise:

```text
puweight__CMS_pileup_2024Up
mt_1__CMS_scale_j_TotalUp
m_vis__CMS_scale_t_DM0_genTau_pT20to40_2024Up
id_wgt_tau_vsJet_Tight_2__CMS_eff_t_DeepTau2018v2p5_VSjet_DM0_pT20to40_2024Up
```

Für **DY, TT, ST, VV und W** sind jeweils **156 Shift-Bezeichnungen** erfasst; Up und Down werden dabei einzeln gezählt.

Für echte Taus habe ich zusätzlich die vollständige konfigurierte Aufteilung geprüft:

- **Tau-ES:** alle 24 Kombinationen vorhanden.
- **TauID gegen Jets:** alle 24 Kombinationen vorhanden.

Das sind jeweils **4 Zerfallsmodi × 3 \(p_T\)-Bereiche × Up/Down**.

„Alle“ gilt dabei für die zum Sample passenden Variationen: Embedding hat eigene Variationen, darunter `EMBtauESshift_*`; Daten enthalten keine solchen Systematik-Branches.

**Die ausstehende Namensanpassung liegt damit in `smhtt_ul`:** Dort fordert [config/shapes/variations.py](./smhtt_ul/config/shapes/variations.py:495) weiterhin beispielsweise `jesUncTotalUp` an. Für diese Anpassung können wir eure vorhandenen Ntuples mit den neuen Namen verwenden.

> Was brauchen wir noch für Infos um das in smhttul umzubauen ?

<details><summary>3 previous messages</summary>

> Ich prüfe, welche technischen Zuordnungen wir schon aus CROWN ableiten können und welche Angaben uns für den Messaufbau noch fehlen.
>
> <details><summary>Explored a file, 2 searches, ran a command</summary>
>
> - Ran `rg -n 'uncert|uncertainty|custom|variation|tau_sf|tau_es|2024|nominal' tau_*.py --glob '*settings*SFs.py' --glob '*settings*sf*.py'; nl -ba config_run3_v15_tau_embedding_tauid_es_sf.py | sed -n '54,70p'; nl -ba config_run3_v15_tau_embedding_tauid_es_sf.py | sed -n '590,650p'`
>
> <details><summary>Explored a file, 2 searches</summary>
>
> - Searched for `CMS_PileUp|CMS_scale_j|CMS_eff_t|CMS_scale_t|singleMuonTriggerSF|tauEsDM|PileUpUp|jesUnc|CMS_eff_m_trigger|CMS_res_met|CMS_htt_ttbarShape|fake_j` in `tau_id_es_measurement`
> - Read `./shapes/produce_shapes_tauid_es.py`
> - Searched for `apply-tauid|apply_tauid|apply_wps` in `produce_shapes_tauid_es.py`
>
> </details>
>
> </details>
>
> <details><summary>Ran 2 commands</summary>
>
> - Ran `nl -ba tau_id_es_measurement/emb_tau_id_sfs_ul.sh | sed -n '468,503p'; rg -n 'CMSSW_BASE|CMSSW_|MorphingTauID' utils/setup* tau_id_es_measurement/emb_tau_id_sfs_ul.sh .gitmodules; python3 - <<'PY'
> from pathlib import Path
> base=Path('/home/sebastian/mnt/work/Embedding')
> print('CMSSW/Combine directories nearby:', [p.name for p in base.iterdir() if any(s in p.name.lower() for s in ['cmssw','combine','tauid','htt'])])
> PY`
> - Ran `cat utils/setup_cmssw_tauid.sh; python3 - <<'PY'
> from pathlib import Path
> roots=[Path('CMSSW_14_1_0_pre4'),Path('/home/sebastian/mnt/work/Embedding/CMSSW_releases')]
> for p in roots:
>  print(str(p), 'exists=',p.exists(), 'symlink=',p.is_symlink())
>  if p.is_dir(): print('entries=',[q.name for q in p.iterdir()][:35])
> PY`
>
> </details>
</details>

**Für die technische Namensanpassung haben wir bereits genug Informationen:** die CROWN-Historie, die aktuellen Shift-Definitionen und die Branchlisten eurer `v2`-Produktion. Dafür brauchen wir von Sofia keine zusätzliche Zuordnung.

Für den vollständigen Messablauf fehlen vor allem drei Dinge:

1. **Die gewünschte Aufteilung der SF- und ES-Messung.**
   Aus dem POG-Rezept brauchen wir die konkreten Vorgaben:
   - DM0, DM1, DM10 und DM11 getrennt oder teilweise zusammengefasst?
   - Welche Tau-\(p_T\)-Bereiche?
   - Gleiche Bereiche für TauID-SF und Energieskala oder unterschiedliche?

   Die vorhandenen CROWN-Systematiken legen diese **Messbereiche nicht automatisch fest**.

2. **Das verbindliche Unsicherheitsmodell für Run 3.**
   Welche Quellen sollen berücksichtigt werden, auf welchen Prozessen und mit welchen Korrelationen? Beispielsweise:
   - Jet-Energieskala als Gesamtunsicherheit oder als einzelne Komponenten?
   - Welche Myon-/Triggerunsicherheiten sind zwischen MC und Embedding gemeinsam?
   - Welche bisherigen Run-2-Hintergrundunsicherheiten gelten weiterhin?

   Dafür sind die beiden CERN-Rezeptseiten beziehungsweise Jans/POGs Festlegungen wichtig.

3. **Der tatsächlich verwendete Datacard-/Fit-Code.**
   Dein Skript ruft `MorphingTauID2017` aus einer CMSSW-Installation auf. Um die neuen Namen bis zum Fit durchzuziehen, müssen wir dessen erwartete Systematiknamen prüfen. Hilfreich wären der entsprechende Quellstand und eine damit erzeugte Datacard. Die im Setup eingetragene `CMSSW_14_1_0_pre4` ist hier aktuell nicht vorhanden.

**Den bisherigen Messgedanken können wir dabei erhalten:** Embedding-TauID und Embedding-Energieskala bleiben die zu messenden Größen. Deshalb sollten wir nicht pauschal sämtliche vorhandenen MC-Variationen auch auf das Embedding-Signal anwenden.

Für die Anpassung der Histogrammproduktion können wir also bereits arbeiten; die endgültige Kategorien- und Fit-Konfiguration braucht noch diese Vorgaben.

> Ich hab keine Ahnung was du von mir willst, den datacard step will ich noch gar nicht machen, sondern erst die histos erzeugen. Was müssen wir tun ?

<details><summary>2 previous messages</summary>

> Du hast recht, ich bin zu weit zum Fit gegangen. Für die Histogramme prüfen wir nur die Variationsdefinitionen und ihre Buchung. Ich schaue jetzt, was dafür konkret geändert werden muss.
>
> <details><summary>Explored 3 files, ran a command</summary>
>
> <details><summary>Explored 3 files</summary>
>
> - Read `./shapes/produce_shapes_tauid_es.py`
> - Read `./config/shapes/variations.py`
> - Read `./run_control.sh`
>
> </details>
>
> - Ran `python3 -u - <<'PY'
> import yaml
> from pathlib import Path
> p=Path('validation_database/Second_try_Run3_2024C/2024_mt_DY.yaml')
> d=yaml.safe_load(p.read_text()); native=d['quantities_per_vars']
> if len(native)==1 and isinstance(next(iter(native.values())),dict): native=next(iter(native.values()))
> for old in ['jesUncTotalUp','metRecoilResolutionUp','metRecoilResponseUp','metUnclusteredEnUp','PileUpUp','tauEsDM0Up','tauMuFakeEsUp','singleMuonTriggerSFUp','vsMuWheel1Up']:
>  print(old, 'present=',old in native)
> print('MET/recoil/trigger native shifts:',[s for s in native if any(t in s.lower() for t in ['met','recoil','trig'])])
> print('topPt weight in DY:', 'topPtReweightWeight' in d['varset'])
> PY`
>
> </details>
</details>

**Für die Histogramme inklusive Systematiken haben wir bereits alle nötigen Informationen. Du musst dafür nichts Weiteres beschaffen.**

Wir müssen konkret drei Dinge tun:

1. **Die neuen Variationen in [config/shapes/variations.py](./smhtt_ul/config/shapes/variations.py:428) definieren.**
   Beispielsweise `PileUpUp` durch `CMS_pileup_2024Up` ersetzen. Bei TauID und Tau-ES müssen die vorhandenen DM-/\(p_T\)-Unterteilungen berücksichtigt werden. Auch Recoil-, MET- und Trigger-Variationen sind vorhanden und lassen sich zuordnen.

2. **Die Buchungen in [produce_shapes_tauid_es.py](./smhtt_ul/shapes/produce_shapes_tauid_es.py:715) für 2024 anpassen.**
   Dort werden diese Definitionen ausgewählt und den Prozessen zugeordnet. Die bestehenden Kategorien, Working Points und das erzeugte Binning können wir dafür weiterverwenden.

3. **Nach dieser Anpassung `--skip-systematic-variations` aus dem CONTROL-Aufruf entfernen.**
   Anschließend starten mit:

   ```sh
   sh run_control.sh
   ```

Dann entstehen in derselben `m_vis.root` **die nominalen Histogramme und die zusätzlichen Systematik-Histogramme**. Die vorhandenen XSEC-Friends und das Binning werden weiterverwendet.

**Der nächste konkrete Schritt ist also die Anpassung dieser beiden Python-Dateien.**

> dann gib mir step by step was ich zu tun habe

<details><summary>5 previous messages</summary>

> Ich lese die aktuellen Variationsdefinitionen und Buchungen, damit ich dir die Änderungen mit konkreten Einfügestellen geben kann.
>
> <details><summary>Explored 4 files, ran a command</summary>
>
> <details><summary>Explored 6 files</summary>
>
> - Read `./config/shapes/variations.py`
> - Read `./shapes/produce_shapes_tauid_es.py`
> - Read `./shapes/utils.py`
> - Read `./config/shapes/variations.py`
> - Read `./config/shapes/process_selection.py`
> - Read `./shapes/produce_shapes_tauid_es.py`
>
> </details>
>
> - Ran `python3 -u - <<'PY'
> import yaml
> from pathlib import Path
> for sample in ['DY','EMB']:
>  d=yaml.safe_load(Path(f'validation_database/Second_try_Run3_2024C/2024_mt_{sample}.yaml').read_text())
>  v=d['quantities_per_vars']
>  if len(v)==1 and isinstance(next(iter(v.values())),dict): v=next(iter(v.values()))
>  print(sample)
>  for prefix in ['CMS_scale_j_','CMS_res_j_','CMS_eff_m_trigger','CMS_scale_met','CMS_res_met']:
>   print(prefix, [s for s in v if s.startswith(prefix)])
> PY`
>
> </details>
>
> <details><summary>Created 2 files</summary>
>
> - Wrote `/tmp/smhtt_manual_2024_booking.txt` (+35 -0)
> - Wrote `/tmp/smhtt_manual_2024_factory.py` (+62 -0)
>
> </details>
>
> Ich gebe dir zwei Einfügeblöcke: einen für die 2024-Variationen und einen für deren Buchung. Bei Trigger und MET unterscheiden sich die Schreibweisen von `Up`/`Down`; ich prüfe die vorgeschlagenen Namen deshalb vorab gegen eure Branchlisten.
>
> <details><summary>Ran a command</summary>
>
> - Ran `python3 -u - <<'PY'
> import ast
> from pathlib import Path
> import yaml
>
> class Replacement:
>     def __init__(self, name, variation):
>         self.name = name
>         self.variation = variation
>
> scope = {'ReplaceVariable': Replacement, 'SHIFT_DIRECTIONS': ('Up', 'Down')}
> factory = Path('/tmp/smhtt_manual_2024_factory.py').read_text()
> exec(compile(factory, '<2024 factory>', 'exec'), scope)
> groups = scope['get_2024_mt_variations']()
> required = {x.variation for group in groups.values() for x in group}
> print('Gruppen:', {key: len(value) for key, value in groups.items()})
> print('Native Shifts:', len(required))
> for sample in ['DY', 'TT', 'ST', 'VV', 'W']:
>     record = yaml.safe_load(Path(f'validation_database/Second_try_Run3_2024C/2024_mt_{sample}.yaml').read_text())
>     native = record['quantities_per_vars']
>     if len(native) == 1 and isinstance(next(iter(native.values())), dict):
>         native = next(iter(native.values()))
>     missing = sorted(required - set(native))
>     assert not missing, (sample, missing)
>     assert len({x.name for group in groups.values() for x in group}) == len(required)
>     assert all(x.name.endswith(('Up', 'Down')) for group in groups.values() for x in group)
>     print(sample, ': alle Namen vorhanden')
>
> source = Path('shapes/produce_shapes_tauid_es.py').read_text()
> needle = '        if not args.skip_systematic_variations:\n'
> assert source.count(needle) == 1
> source = source.replace(needle, needle + Path('/tmp/smhtt_manual_2024_booking.txt').read_text() + '\n', 1)
> ast.parse(source)
> ast.parse(Path('config/shapes/variations.py').read_text() + '\n\n' + factory)
> print('Syntax beider vorgeschlagenen Einfuegungen: OK')
> PY`
>
> </details>
</details>

Wir passen jetzt **die bisher gebuchten Systematikgruppen für `mt/TauID_ES` an eure 2024-Ntuples an**. Die folgenden 102 CROWN-Shift-Namen habe ich gegen alle fünf MC-Validierungsdateien geprüft.

**1. In [config/shapes/variations.py](./smhtt_ul/config/shapes/variations.py:25) direkt unter**

```python
SHIFT_DIRECTIONS = ("Up", "Down")
```

**diese Funktion einfügen:**

```python
def get_2024_mt_variations():
    """Variationsgruppen fuer mt/TauID_ES aus der 2024-Produktion."""
    groups = {
        "jet_es": [
            f"CMS_scale_j_{source}"
            for source in (
                "Total", "Absolute", "Absolute_2024",
                "BBEC1", "BBEC1_2024", "EC2", "EC2_2024",
                "FlavorQCD", "HF", "HF_2024",
                "RelativeBal", "RelativeSample_2024",
            )
        ],
        "pileup": ["CMS_pileup_2024"],
        "recoil": [
            "CMS_res_met_recoil_resolution_2024",
            "CMS_scale_met_recoil_response_2024",
        ],
        "tau_es": [
            f"CMS_scale_t_DM{dm}_genTau_pT{pt}_2024"
            for dm in (0, 1, 10, 11)
            for pt in ("20to40", "40to60", "60toInf")
        ],
        "tau_id": [
            f"CMS_eff_t_DeepTau2018v2p5_VSjet_DM{dm}_pT{pt}_2024"
            for dm in (0, 1, 10, 11)
            for pt in ("20to40", "40to60", "60toInf")
        ],
        "mu_fake_es": [
            f"CMS_scale_t_DM{dm}_genMuon_2024"
            for dm in (0, 1, 10, 11)
        ],
        "mu_fake_rate": [
            f"CMS_fake_t_DeepTau2018v2p5_VSmu_wheel{wheel}_2024"
            for wheel in range(1, 6)
        ],
    }

    result = {
        key: [
            ReplaceVariable(base + shift, base + shift)
            for base in bases
            for shift in SHIFT_DIRECTIONS
        ]
        for key, bases in groups.items()
    }

    # Erstes Argument: Histogrammname.
    # Zweites Argument: exakter Shiftname aus den CROWN-Ntuples.
    result["met_unclustered"] = [
        ReplaceVariable(
            f"CMS_scale_met_unclustered_energy_2024{shift}",
            f"CMS_scale_met_unclustered_energy{shift}_2024",
        )
        for shift in SHIFT_DIRECTIONS
    ]

    result["trigger_eff_mt"] = [
        ReplaceVariable(base + shift, base + shift.upper())
        for base in (
            "CMS_eff_m_trigger_stat_2024",
            "CMS_eff_m_trigger_syst",
        )
        for shift in SHIFT_DIRECTIONS
    ]

    return result
```

Diese Funktion stellt die passenden Variationsgruppen bereit. Die besondere Schreibweise der Trigger- und MET-Branches wird dabei berücksichtigt.

**2. In [produce_shapes_tauid_es.py](./smhtt_ul/shapes/produce_shapes_tauid_es.py:715) diese Zeile suchen:**

```python
        if not args.skip_systematic_variations:
```

**Direkt darunter, vor dem Kommentar `# Book variations common to all channels.`, folgenden Block einfügen. Die Einrückung gehört dazu:**

```python
            if (
                args.era == "2024"
                and channel == "mt"
                and args.special_analysis == "TauID_ES"
            ):
                syst = variations.get_2024_mt_variations()

                _book_histogram(
                    processes=simulatedProcsDS[channel],
                    variations=(
                        syst["jet_es"] + syst["pileup"]
                        + syst["met_unclustered"] + syst["trigger_eff_mt"]
                    ),
                )

                _book_histogram(
                    processes=({"ztt", "zj", "zl", "w"} & procS) | signalsS,
                    variations=syst["recoil"],
                )

                _book_histogram(
                    processes={"ttt", "ttl", "ttj"} & procS,
                    variations=variations.top_pt,
                )

                _book_histogram(
                    processes=(trueTauBkgS | leptonFakesS | signalsS) - {"zl"},
                    variations=syst["tau_es"] + syst["tau_id"],
                )

                _book_histogram(
                    processes=jetFakesDS[channel],
                    variations=variations.jet_to_tau_fake,
                )

                _book_histogram(
                    processes={"zl"} & procS,
                    variations=syst["mu_fake_es"] + syst["mu_fake_rate"],
                )

                continue
```

Dieser Block verwendet die neuen Gruppen mit der bisherigen Prozesszuordnung. Das `continue` überspringt anschließend die alten Systematikbuchungen für diesen 2024-Lauf.

**3. Im CONTROL-Aufruf in [emb_tau_id_sfs_ul.sh](./smhtt_ul/tau_id_es_measurement/emb_tau_id_sfs_ul.sh:152) diese komplette Zeile entfernen:**

```sh
            --skip-systematic-variations \
```

Damit werden die neuen Buchungen aktiviert.

**4. Dateien speichern und die Syntax prüfen:**

```sh
cd /work/skaiser/Embedding/SMHTT_UL/smhtt_ul

python3 -m py_compile config/shapes/variations.py shapes/produce_shapes_tauid_es.py
```

Wenn das ohne Fehlermeldung durchläuft und XSEC erfolgreich abgeschlossen ist:

```sh
sh run_control.sh
```

Der Lauf erzeugt die Histogramme in `m_vis.root` neu: **nominale Histogramme plus die gebuchten Systematikvorlagen**. XSEC und BINNING werden dabei weiterverwendet.

Mit `ES_UP="0.0"` und `ES_DOWN="0.0"` bleibt der zusätzliche **Embedding-ES-Scan** auf den nominalen Punkt begrenzt. Die MC-Systematikvorlagen werden trotzdem erzeugt.

Ich habe die vorgeschlagenen Namen und die Syntax geprüft; ein vollständiger ROOT-Lauf steht noch aus.

> erkläre mir warum wir get_2024_mt_variations brauchen, was es verändetr und warum wir es so und nicht anders machen

<details><summary>2 previous messages</summary>

> Ich schaue kurz auf deine aktuelle Funktion und ihren Aufruf. Dann erkläre ich dir, welche Änderungen nötig sind und warum ich sie in dieser Funktion gebündelt habe.
>
> <details><summary>Explored 4 files, 2 searches</summary>
>
> - Read `./ntuple_processor/variations.py`
> - Read `./ntuple_processor/booking.py`
> - Read `./shapes/utils.py`
> - Searched for `get_2024_mt_variations|SHIFT_DIRECTIONS|pileup_reweighting|jet_es =` in `variations.py`
> - Read `./config/shapes/variations.py`
> - Searched for `get_2024_mt_variations` in `produce_shapes_tauid_es.py`
>
> </details>
</details>

**Wir brauchen die korrekte Zuordnung zu euren 2024-Branches. Die Funktion `get_2024_mt_variations()` ist meine vorgeschlagene Art, diese Zuordnung an einer Stelle zu bündeln.** Man könnte den Code auch anders organisieren.

Der Ausgangspunkt ist: Der bisherige SMHTT-Code fordert beispielsweise `PileUpUp` an. Eure Ntuples enthalten dafür `CMS_pileup_2024Up`. Ohne Anpassung sucht der Code einen Namen, den es nicht gibt, und bricht ab.

Die vorgeschlagene Funktion liefert dafür solche Anweisungen:

```python
ReplaceVariable(
    "CMS_pileup_2024Up",  # Bezeichnung des zusätzlichen Histogramms
    "CMS_pileup_2024Up",  # Gesuchter Shiftname im CROWN-Ntuple
)
```

Beim Erzeugen dieses zusätzlichen Histogramms wird dadurch beispielsweise das Gewicht ausgetauscht:

```text
Nominal:    puweight
Pileup-Up:  puweight__CMS_pileup_2024Up
```

**Die Funktion berechnet dabei kein neues Pileup-Gewicht.** Das veränderte Gewicht steht bereits im Ntuple. SMHTT bekommt die Anweisung, es für ein zusätzliches Histogramm zu verwenden.

Die Funktion gibt diese Anweisungen nach Gruppen sortiert zurück:

```python
syst = variations.get_2024_mt_variations()

syst["pileup"]          # Pileup-Variationen
syst["tau_es"]          # Tau-Energieskalen-Variationen
syst["trigger_eff_mt"]  # Trigger-Variationen
```

Erst der neue Buchungsblock in `produce_shapes_tauid_es.py` entscheidet anschließend, **für welche Prozesse** diese Histogramme erzeugt werden.

Ich habe diese Form aus drei Gründen vorgeschlagen:

- **Die 2024-Definitionen stehen zusammen.** Alte Run-2-Definitionen können weiterhin verwendet werden.
- **Besondere Schreibweisen werden zentral behandelt.** Eure Trigger-Branches verwenden etwa `UP/DOWN`; bei MET steht das Jahr an einer anderen Position.
- **Wiederholungen werden vermieden.** Die Schleifen erzeugen zuverlässig alle Kombinationen aus DM, \(p_T\)-Bereich und Up/Down.

Die bisher vorhandenen Listen direkt eraabhängig umzubauen oder eine separate 2024-Konfigurationsdatei anzulegen wäre ebenfalls möglich. Die Funktion ermöglicht hier eine Ergänzung mit wenigen Eingriffen in den bestehenden Ablauf.

**Inhaltlich verändert sich die Systematikproduktion:** Sie verwendet die vorhandenen 2024-Variationen und erzeugt beispielsweise getrennte Tau-ES-Histogramme für die drei \(p_T\)-Bereiche. Die nominalen Schnitte und Gewichte werden dadurch nicht verändert.

Eine Präzisierung zu meinem Vorschlag: Er umfasst **102 ausgewählte native Shifts passend zu den bisherigen Buchungsgruppen**, nicht sämtliche 156 verfügbaren MC-Shifts. Die Funktion allein erzeugt noch keine Histogramme; dafür braucht es ihren Aufruf im Buchungsblock.

> Aber was macht der Code genau, erkläre ihn mirt

Ich gehe die vorgeschlagene Funktion von oben nach unten durch. **Sie baut eine Sammlung von Anweisungen auf, welche zusätzlichen Histogramme erzeugt werden sollen.**

**1. Die Funktion bekommt einen Namen**

```python
def get_2024_mt_variations():
```

Damit definieren wir die Funktion. Ihr Inhalt wird ausgeführt, wenn später jemand schreibt:

```python
syst = get_2024_mt_variations()
```

Der zurückgegebene Inhalt wird dann in der Variablen `syst` gespeichert.

**2. `groups` ordnet Variationsnamen in Gruppen ein**

```python
groups = {
    "pileup": ["CMS_pileup_2024"],
    ...
}
```

Die geschweiften Klammern `{}` erzeugen ein **Dictionary**, also eine Zuordnung:

```text
Gruppenname → Liste der zugehörigen Namen
```

Hier bedeutet das:

```text
"pileup" → ["CMS_pileup_2024"]
```

`"pileup"` ist unser frei gewählter Gruppenname. `"CMS_pileup_2024"` gehört zum tatsächlichen Namen aus CROWN. `Up` und `Down` werden später angehängt.

Die eckigen Klammern `[]` kennzeichnen eine Liste.

**3. Die Schleifen erzeugen wiederkehrende Namen**

Zum Beispiel:

```python
"jet_es": [
    f"CMS_scale_j_{source}"
    for source in ("Total", "Absolute", "Absolute_2024")
]
```

Python setzt nacheinander die Werte für `source` ein. Das `f` vor dem Text erlaubt, eine Variable mit `{source}` einzufügen.

Das Ergebnis ist:

```python
"jet_es": [
    "CMS_scale_j_Total",
    "CMS_scale_j_Absolute",
    "CMS_scale_j_Absolute_2024",
]
```

Bei Tau-ES passiert dasselbe mit zwei Schleifen:

```python
"tau_es": [
    f"CMS_scale_t_DM{dm}_genTau_pT{pt}_2024"
    for dm in (0, 1, 10, 11)
    for pt in ("20to40", "40to60", "60toInf")
]
```

Für jeden Zerfallsmodus werden alle drei \(p_T\)-Bereiche eingesetzt. Beispielsweise entstehen:

```text
CMS_scale_t_DM0_genTau_pT20to40_2024
CMS_scale_t_DM0_genTau_pT40to60_2024
CMS_scale_t_DM0_genTau_pT60toInf_2024
CMS_scale_t_DM1_genTau_pT20to40_2024
...
```

**Diese Schleifen erzeugen Texte. Sie laufen hier noch nicht über Ereignisse oder Tau-Kandidaten.**

**4. Aus den Namen werden `ReplaceVariable`-Anweisungen**

Dieser Teil:

```python
result = {
    key: [
        ReplaceVariable(base + shift, base + shift)
        for base in bases
        for shift in SHIFT_DIRECTIONS
    ]
    for key, bases in groups.items()
}
```

ist eine kompakte Schreibweise für:

```python
result = {}

for key, bases in groups.items():
    result[key] = []

    for base in bases:
        for shift in ("Up", "Down"):
            name = base + shift
            result[key].append(ReplaceVariable(name, name))
```

Dabei bedeutet:

- `groups.items()`: Nimm jeweils einen Gruppennamen und seine Liste.
- `base`: Einer der Namen aus dieser Liste.
- `shift`: Erst `"Up"`, anschließend `"Down"`.
- `base + shift`: Hänge die beiden Texte aneinander.
- `.append(...)`: Füge eine Anweisung zur Ergebnisliste hinzu.

Für Pileup entsteht dadurch:

```python
result["pileup"] = [
    ReplaceVariable("CMS_pileup_2024Up", "CMS_pileup_2024Up"),
    ReplaceVariable("CMS_pileup_2024Down", "CMS_pileup_2024Down"),
]
```

Bei `ReplaceVariable` haben die beiden Argumente unterschiedliche Aufgaben:

```python
ReplaceVariable(
    "Name des zusätzlichen Histogramms",
    "Gesuchter Shiftname im Ntuple",
)
```

**5. MET und Trigger werden wegen ihrer Schreibweise separat ergänzt**

Bei MET steht das Jahr im Ntuple hinter der Richtung:

```python
ReplaceVariable(
    "CMS_scale_met_unclustered_energy_2024Up",
    "CMS_scale_met_unclustered_energyUp_2024",
)
```

Der zweite Name muss exakt zum Ntuple passen. Für das Histogramm verwenden wir eine einheitliche Schreibweise mit `Up` am Ende.

Beim Trigger verwendet CROWN Großbuchstaben:

```python
ReplaceVariable(base + shift, base + shift.upper())
```

Zum Beispiel:

```python
ReplaceVariable(
    "CMS_eff_m_trigger_stat_2024Up",
    "CMS_eff_m_trigger_stat_2024UP",
)
```

`"Up".upper()` ergibt `"UP"`.

**6. `return result` gibt die fertigen Gruppen zurück**

```python
return result
```

Der Histogrammproduzent kann sie anschließend auswählen:

```python
syst = variations.get_2024_mt_variations()

_book_histogram(
    processes=simulatedProcsDS[channel],
    variations=syst["pileup"],
)
```

Damit werden die Pileup-Anweisungen für die ausgewählten MC-Prozesse gebucht.

Bei der späteren Ereignisverarbeitung verwendet das nominale Histogramm:

```text
puweight
```

Das zusätzliche Pileup-Up-Histogramm verwendet:

```text
puweight__CMS_pileup_2024Up
```

Die Ereignisse erhalten dadurch andere Gewichte und füllen ein eigenes Histogramm. **Die Funktion selbst liefert nur die Anweisungen dafür; das Lesen der Ereignisse und Füllen der Histogramme übernimmt anschließend der Histogrammproduzent.**

> Heißt das pro Systematikw wird dann ein neues Histo erzeugt ?

**Ja. Pro gebuchter Variation entsteht ein zusätzliches Histogramm — jeweils für den betroffenen Prozess, die Kategorie und die dargestellte Variable.**

Für eine Systematik werden normalerweise **zwei** Histogramme erzeugt: `Up` und `Down`.

Beispiel für **ZTT, Kategorie DM0, Variable `m_vis`**:

| Histogramm | Verwendetes Pileup-Gewicht |
|---|---|
| Nominal | `puweight` |
| Pileup Up | `puweight__CMS_pileup_2024Up` |
| Pileup Down | `puweight__CMS_pileup_2024Down` |

Dabei wird jeweils eine Unsicherheitsquelle einzeln variiert; die übrigen Einstellungen bleiben nominal.

**Die Histogramme liegen unter unterschiedlichen Namen in derselben `m_vis.root`.** Es entsteht nicht für jede Systematik eine eigene ROOT-Datei.

> Und wo stehen die ganzen Systematiken für run2 ? wo werden die ausgelesen ? Haben wir alle ähnlichen Systematiken wie in Run2 oder woher hast du die Liste

<details><summary>2 previous messages</summary>

> Ich vergleiche die bisherigen Definitionen und Buchungen mit den 2024-Branchlisten. Dann kann ich dir zeigen, woher die vorgeschlagene Liste kommt und welche Unterschiede zu Run 2 bleiben.
>
> <details><summary>Explored 3 files, 2 searches</summary>
>
> - Read `./ntuple_processor/booking.py`
> - Read `./ntuple_processor/variations.py`
> - Searched for `^    CMS_pileup_2024Up:|^    CMS_scale_j_TotalUp:|^    CMS_eff_t_DeepTau2018v2p5_VSjet_DM0_pT20to40_2024Up:|^    CMS_res_met_recoil_resolution_2024Up:|^    CMS_scale_met_unclustered_energyUp_2024:|^    CMS_eff_m_trigger_stat_2024UP:` in `2024_mt_DY.yaml`
> - Searched for `^def get_2024|^pileup_reweighting|^jet_es|^tau_es_|^emb_tau_es_|^recoil_|^met_unclustered|^mu_fake_es_inc|^tau_id_eff_lt|^jet_to_tau_fake|^zll_mt_fake_rate|^trigger_eff_mt|^prefiring|^top_pt|^class .*Variations` in `variations.py`
> - Read `./shapes/produce_shapes_tauid_es.py`
>
> </details>
</details>

**Die bisherigen Run-2-Definitionen stehen bereits in deiner geöffneten `config/shapes/variations.py`.** Meine vorgeschlagene 2024-Liste stammt aus diesen bisherigen Buchungen und euren tatsächlich vorhandenen Ntuple-Branches.

**Wo werden sie definiert und verwendet?**

Zum Beispiel steht in [variations.py, Zeile 429](./smhtt_ul/config/shapes/variations.py:429):

```python
pileup_reweighting = [
    ReplaceVariable("CMS_PileUpUp", "PileUpUp"),
    ReplaceVariable("CMS_PileUpDown", "PileUpDown"),
]
```

Der Histogrammproduzent importiert diese Datei bei [Zeile 31](./smhtt_ul/shapes/produce_shapes_tauid_es.py:31):

```python
import config.shapes.variations as variations
```

Er entscheidet anschließend, welche Gruppen verwendet werden. Beispielsweise bei [Zeile 751](./smhtt_ul/shapes/produce_shapes_tauid_es.py:751):

```python
_book_histogram(
    processes=simulatedProcsDS[channel],
    variations=[variations.met_unclustered, variations.pileup_reweighting],
)
```

**Eine Definition in `variations.py` allein bedeutet deshalb noch nicht, dass sie auch verwendet wird.**

**Woher kennt der Code die verfügbaren Ntuple-Variationen?**

[ntuple_processor/booking.py, Zeile 360](./smhtt_ul/ntuple_processor/booking.py:360) liest die Branchliste aus dem ROOT-Tree. Ein Name wie

```text
puweight__CMS_pileup_2024Up
```

wird in zwei Teile zerlegt:

```text
Größe:       puweight
Variation:   CMS_pileup_2024Up
```

Diese Informationen stehen anschließend auch in euren Validierungs-YAMLs. `ReplaceVariable` verwendet sie, um beim zusätzlichen Histogramm die betroffenen Variablen auszutauschen.

**Haben wir dieselben Systematiken wie in Run 2?**

Der Vorschlag übernimmt die **bisher gebuchten Unsicherheitsgruppen für `mt/TauID_ES`**. Die einzelnen Unterteilungen sind teilweise anders:

| Gruppe | Bisherige Buchung | Vorschlag für 2024 |
|---|---:|---:|
| Jet-Energieskala | 28 Quellen × Up/Down | 12 vorhandene Quellen × Up/Down |
| Pileup | 1 Paar | 1 Paar |
| Recoil: Auflösung und Response | 2 Paare | 2 Paare |
| Unclustered MET | 1 Paar | 1 Paar |
| Tau-Energieskala auf MC | 4 Paare nach DM | 12 Paare nach DM und \(p_T\) |
| TauID auf MC | 4 Paare nach DM | 12 Paare nach DM und \(p_T\) |
| Myon→Tau-Fake-Energieskala | 1 Paar | 4 Paare nach DM |
| Myon→Tau-Fakerate | 5 Paare | 5 Paare |
| Myontrigger | 1 Paar | 2 Paare: statistisch/systematisch |

Top-\(p_T\) und Jet→Tau-Fake kommen weiterhin über ihre bisherigen Gewichtsformeln hinzu. Die speziellen HEM-Variationen für 2018 und Prefiring für 2016/2017 werden bei 2024 nicht angefordert.

**Woher kommen meine 102 Namen?**

Ich habe:

1. die bisherigen Aufrufe in `produce_shapes_tauid_es.py` genommen;
2. die entsprechenden Gruppen in euren [2024-Validierungsdaten](./smhtt_ul/validation_database/Second_try_Run3_2024C/2024_mt_DY.yaml:9995) gesucht;
3. deren Bedeutung und Aufteilung mit der lokalen CROWN-Konfiguration abgeglichen.

**Die 102 sind also eine technische Auswahl aus eurem Code und euren Ntuples.** Sie sind keine vollständige POG-Liste und umfassen nicht alle 156 vorhandenen MC-Shifts. Beispielsweise sind zusätzliche JER-, Myon-ID- und Myon-Isolationsvariationen vorhanden, die der bisherige Produzent hier ebenfalls nicht bucht. Insbesondere bei JES ist die Übertragung wegen der anderen Quellenaufteilung keine reine Umbenennung.

> Heißt das wir schreiben auch für 2024 mehr in variation s.py als wir später verwenden ? also 102 statt 156 ?

**Die 156 stehen für die verfügbaren Variationen in euren MC-Ntuples. Die 102 stehen für unsere vorgeschlagene Auswahl daraus.**

| Stelle | Anzahl und Bedeutung |
|---|---|
| CROWN-Ntuples | **156** verfügbare Shift-Namen |
| Vorgeschlagene Funktion `get_2024_mt_variations()` | **102** ausgewählte Shift-Namen |
| Neuer Buchungsblock | Verwendet diese **102**, verteilt auf die passenden Prozesse |

Die übrigen **54 Ntuple-Variationen werden in diesem Vorschlag nicht angefordert**. Die Funktion enthält also bereits die Auswahl; sie definiert nicht erst 156 und verwendet anschließend nur 102.

**Für die gesamte `variations.py` stimmt deine grundsätzliche Beobachtung:** Dort stehen zusätzlich Definitionen für Run 2 und andere Kanäle, die dein 2024-`mt`-Lauf nicht verwendet. Entscheidend sind die tatsächlichen Aufrufe in `produce_shapes_tauid_es.py`.

> wieso verwendest du 54 nicht und welche ?

<details><summary>2 previous messages</summary>

> Ich liste die 54 ausgelassenen Shifts aus eurer aktuellen Branchliste auf und prüfe, welche Größen sie verändern. Die bisherige Auswahl orientierte sich an den alten Buchungen; daraus folgt noch nicht, dass diese 54 für 2024 unwichtig sind.
>
> <details><summary>Explored 2 files, a search, ran a command</summary>
>
> <details><summary>Explored 2 files, a search</summary>
>
> - Read `./config/shapes/channel_selection.py`
> - Read `./config/shapes/process_selection.py`
> - Searched for `vsEle|EleFake|ele_fake|muon|mu_es|mu_scale|electron.*scale|ele_es` in `produce_shapes_tauid_es.py`
>
> </details>
>
> - Ran `python3 -u - <<'PY'
> from pathlib import Path
> import yaml
> class Replacement:
>  def __init__(self,name,variation): self.name=name; self.variation=variation
> scope={'ReplaceVariable':Replacement,'SHIFT_DIRECTIONS':('Up','Down')}
> exec(Path('/tmp/smhtt_manual_2024_factory.py').read_text(),scope)
> chosen={x.variation for items in scope['get_2024_mt_variations']().values() for x in items}
> d=yaml.safe_load(Path('validation_database/Second_try_Run3_2024C/2024_mt_DY.yaml').read_text())
> v=d['quantities_per_vars']
> if len(v)==1 and isinstance(next(iter(v.values())),dict): v=next(iter(v.values()))
> missing=sorted(set(v)-chosen)
> print('Omitted:',len(missing))
> for name in missing:
>  print(name, '=>', ', '.join(v[name]))
> PY`
>
> </details>
</details>

**Ich hatte die 54 weggelassen, weil ich zunächst nur die bisher im alten `mt/TauID_ES`-Ablauf gebuchten Gruppen übertragen habe. Für deinen Wunsch nach allen verfügbaren Variationen war dieser Vorschlag unvollständig.** Es gibt daraus keine Begründung, dass die übrigen 54 unwichtig wären.

Diese Gruppen fehlen im 102er-Vorschlag:

| Gruppe | Anzahl inklusive Up/Down |
|---|---:|
| Jet-Energieauflösung — JER | 2 |
| Myon-ID: statistisch und systematisch | 4 |
| Myon-Isolation: statistisch und systematisch | 4 |
| Elektron→Tau-Fakerate / VSe-SF | 16 |
| Energieskala von Elektronen, die als Tau rekonstruiert werden | 16 |
| Elektron-Energieskala und -auflösung | 4 |
| Myon-Impulsskala und -auflösung | 8 |
| **Summe** | **54** |

Die konkreten Namensbasen aus eurer [2024-Branchliste](./smhtt_ul/validation_database/Second_try_Run3_2024C/2024_mt_DY.yaml:9995) sind:

```text
# Jet-Auflösung
CMS_res_j_2024

# Myon-ID
CMS_eff_m_id_stat_2024
CMS_eff_m_id_syst

# Myon-Isolation
CMS_eff_m_iso_stat_2024
CMS_eff_m_iso_syst

# Elektron→Tau-Fakerate
CMS_fake_t_DeepTau2018v2p5_VSe_DM{dm}_{region}_2024

# Elektron→Tau-Energieskala
CMS_scale_t_DM{dm}_genElectron_{region}_2024

# Elektron-Energieskala und -auflösung
CMS_scale_e
CMS_res_e

# Myon-Impulsskala und -auflösung
CMS_scale_m_stat
CMS_scale_m_syst2024
CMS_res_m_stat
CMS_res_m_syst_2024
```

An jede Basis wird jeweils **`Up` und `Down`** angehängt. Bei den beiden Elektron→Tau-Gruppen gilt:

```text
dm     = 0, 1, 10, 11
region = barrel, endcap
```

Deshalb entstehen dort jeweils \(4 \times 2 \times 2 = 16\) Variationen.

**Diese Quellen können auch deinen μτ-Kanal beeinflussen.** Beispielsweise verändert die Myon-ID das verwendete Ereignisgewicht, die Myon-Impulsskala verändert `m_vis`, und Elektron-Energieskala/-auflösung können das Extraelektron-Veto verändern.

Für **alle verfügbaren MC-Systematik-Histogramme** müssen wir diese Gruppen also zusätzlich berücksichtigen. Die bisher vorgeschlagene Funktion mit 102 Shifts ist dafür entsprechend zu erweitern; die Prozesszuordnung muss dabei zum jeweiligen Effekt passen.

> warum hast du nur die 102 genommen ?

Ich habe deine Vorgabe **„Messablauf beibehalten“ zu eng ausgelegt**: Ich habe die im alten Produzenten gebuchten Systematikgruppen als Filter genommen und dafür die passenden 2024-Variationen ausgewählt. Daraus wurden die 102.

**Das war meine Implementierungsentscheidung — keine POG-Vorgabe und keine physikalisch begründete Auswahl.** Ich hatte nicht nachgewiesen, dass die übrigen 54 entfallen dürfen.

Du wolltest Histogramme mit allen verfügbaren Variationen. Dafür war mein Vorschlag unvollständig. Ich hätte zuerst alle 156 MC-Shifts vollständig gegenüberstellen und ihre Buchung prüfen müssen, statt die 102 als fertige Lösung vorzugeben.

> haben wir mit den 102 denn alle die für Run2 auch verwendet wurden ?

**Die allgemeinen Systematikgruppen des bisherigen `mt/TauID_ES`-Ablaufs sind übernommen. Eine identische Übernahme jeder einzelnen Run-2-Variation ist es aber nicht.**

Die Unterschiede sind:

- **JES:** Im bisherigen Code stehen 28 Quellen, eure 2024-Ntuples enthalten 12. Das ist eine andere Aufteilung; eine vollständige physikalische Entsprechung habe ich noch nicht nachgewiesen.
- **Tau-ES und TauID:** Die bisherigen Gruppen sind enthalten, jetzt zusätzlich nach Tau-\(p_T\) aufgeteilt.
- **Trigger:** Das bisherige Up/Down-Paar wird durch getrennte statistische und systematische Variationen ersetzt.
- **HEM und Prefiring:** Die speziellen Buchungen für 2018 beziehungsweise 2016/2017 sind im 2024-Vorschlag nicht enthalten.
- **Top-\(p_T\) und Jet→Tau-Fake:** Werden zusätzlich über die bisherigen Gewichtsformeln gebucht. Sie zählen nicht zu den 102 nativen Shifts.

**Die 54 ausgelassenen Shifts sind die Differenz zur verfügbaren 2024-Branchliste.** Sie bedeuten nicht, dass gegenüber dem bisherigen Run-2-`mt`-Ablauf 54 Variationen verloren gegangen wären.

Meine frühere Aussage „gleicher Umfang“ war deshalb zu ungenau: **Die Gruppen wurden übertragen; besonders die JES-Einzelquellen brauchen einen genaueren Abgleich.**

> ICh will alles verwenden was es für 2024 an Systematiken gibt, je mehr desto besser oder ? Was muss ich tun ?

<details><summary>6 previous messages</summary>

> Für die Histogrammproduktion können wir alle vorhandenen 2024-Variationen erzeugen. Mehr Histogrammvorlagen helfen beim Prüfen; sie bedeuten aber nicht automatisch mehr unabhängige Unsicherheiten. Ich prüfe die vollständige Buchung getrennt für MC und Embedding und berücksichtige dabei auch die vorhandenen ES-Scanpunkte.
>
> <details><summary>Explored 5 files, a search, ran a command</summary>
>
> <details><summary>Explored 5 files, a search</summary>
>
> - Searched for `get_2024_mt_variations|skip_systematic_variations|_book_histogram =|for channel in args.channels|quantities_per_vars|add_tauES` in `produce_shapes_tauid_es.py`
> - Read `./shapes/produce_shapes_tauid_es.py`
> - Read `./shapes/utils.py`
> - Read `./ntuple_processor/variations.py`
> - Read `./run_control.sh`
> - Read `./tau_id_es_measurement/emb_tau_id_sfs_ul.sh`
>
> </details>
>
> - Ran `python3 -u - <<'PY'
> from pathlib import Path
> import yaml,re
> for sample in ['DY','TT','ST','VV','W','EMB','data']:
>  d=yaml.safe_load(Path(f'validation_database/Second_try_Run3_2024C/2024_mt_{sample}.yaml').read_text())
>  v=d.get('quantities_per_vars',{})
>  if len(v)==1 and isinstance(next(iter(v.values())),dict): v=next(iter(v.values()))
>  scans=[s for s in v if s.startswith('EMBtauESshift_')]
>  syst=[s for s in v if not s.startswith('EMBtauESshift_')]
>  print(sample,'native=',len(v),'ESscan=',len(scans),'others=',len(syst))
>  normalized={}
>  for s in syst:
>   n=re.sub(r'(Up|Down)_(2024)$',r'_\2\1',s)
>   n=re.sub(r'(UP|DOWN)$',lambda m: m.group(1).title(),n)
>   if n in normalized: print('OUTPUT COLLISION:',s,normalized[n])
>   normalized[n]=s
>  print('unusual_suffixes=',[s for s in syst if not s.endswith(('Up','Down'))])
>  if sample=='EMB': print('EMB_systs=',syst)
>  print('top?', [s for s in syst if 'top' in s.lower() or 'ttbar' in s.lower()])
> PY`
>
> </details>
>
> <details><summary>Searched the web</summary>
>
> Searched the web for `site.twiki.cern.ch CMS JEC uncertainty total sources quadrature ...`
>
> </details>
>
> <details><summary>Created 2 files</summary>
>
> - Wrote `/tmp/smhtt_all_native_2024_booking.txt` (+26 -0)
> - Wrote `/tmp/smhtt_all_native_2024_factory.py` (+33 -0)
>
> </details>
>
> Die Branchlisten bestätigen: Jede MC-Gruppe hat 156 Variationen. Embedding hat 10 reguläre Variationen sowie 400 ES-Scanpunkte. Ich gebe dir dafür eine Buchung, die die verfügbaren Namen je Datensatz ausliest und die bisherige 102er-Auswahl ersetzt. Die ES-Scanpunkte bleiben über die separaten Scan-Einstellungen steuerbar.
>
> <details><summary>Ran a command</summary>
>
> - Ran `python3 -u - <<'PY'
> import ast
> from pathlib import Path
> import yaml
>
> class Replacement:
>  def __init__(self,name,variation): self.name=name; self.variation=variation
>
> factory=Path('/tmp/smhtt_all_native_2024_factory.py').read_text()
> scope={'ReplaceVariable':Replacement}
> exec(compile(factory,'<all-native helper>','exec'),scope)
> for sample in ['DY','TT','ST','VV','W','EMB','data']:
>  doc=yaml.safe_load(Path(f'validation_database/Second_try_Run3_2024C/2024_mt_{sample}.yaml').read_text())
>  native=doc.get('quantities_per_vars',{})
>  if len(native)==1 and isinstance(next(iter(native.values())),dict): native=next(iter(native.values()))
>  result=scope['get_2024_mt_variations'](native)
>  expected={s for s in native if not s.startswith('EMBtauESshift_')}
>  assert {x.variation for x in result}==expected
>  assert len({x.name for x in result})==len(result)
>  assert all(x.name.endswith(('Up','Down')) for x in result)
>  assert all(f'{q}__{x.variation}' in doc['varset'] for x in result for q in native[x.variation])
>  pairs={}
>  for x in result:
>   suffix='Down' if x.name.endswith('Down') else 'Up'
>   pairs.setdefault(x.name[:-len(suffix)],set()).add(suffix)
>  assert all(s=={'Up','Down'} for s in pairs.values())
>  print(sample,':',len(result),'Shifts, vollstaendig, Branches und Up/Down-Paare OK')
>
> config=Path('config/shapes/variations.py').read_text()
> assert 'def get_2024_mt_variations' not in config
> config=config.replace('SHIFT_DIRECTIONS = ("Up", "Down")','SHIFT_DIRECTIONS = ("Up", "Down")\n\n\n'+factory,1)
> ast.parse(config)
> producer=Path('shapes/produce_shapes_tauid_es.py').read_text()
> needle='        if not args.skip_systematic_variations:\n'
> assert producer.count(needle)==1
> producer=producer.replace(needle,needle+Path('/tmp/smhtt_all_native_2024_booking.txt').read_text()+'\n',1)
> ast.parse(producer)
> print('Syntax der vorgeschlagenen Einfuegungen: OK')
> PY`
>
> </details>
</details>

**Für die Histogrammproduktion können wir alle verfügbaren Ntuple-Variationen erzeugen.** Mehr Vorlagen helfen beim Vergleichen. Sie sind aber nicht automatisch unabhängige Unsicherheiten: Beispielsweise setzt sich die JES-Gesamtunsicherheit aus Einzelquellen zusammen. [CMS-JES-Dokumentation](https://cds.cern.ch/record/1454659/files/DP2012_006.pdf)

Wir ersetzen deshalb die feste 102er-Auswahl durch das **Auslesen aller vorhandenen Shifts je Datensatz**. Ich habe diesen Ansatz gegen eure Validierungsdateien geprüft.

**1. In [config/shapes/variations.py](./smhtt_ul/config/shapes/variations.py:25) diese Funktion verwenden. Falls du meinen bisherigen 102er-Vorschlag eingefügt hast, ersetze dessen Funktion vollständig:**

```python
def get_2024_mt_variations(quantities_per_vars):
    """Alle vorhandenen Systematik-Shifts; EMB-ES-Scanpunkte laufen separat."""
    result = []
    histogram_names = set()

    for native_name in sorted(quantities_per_vars):
        if native_name.startswith("EMBtauESshift_"):
            continue

        histogram_name = native_name

        if native_name.startswith("singleMuonTriggerSF"):
            histogram_name = native_name.replace(
                "singleMuonTriggerSF", "CMS_eff_m_trigger_emb_2024", 1
            )

        # Nur das Histogrammetikett vereinheitlichen.
        # Der zweite Name in ReplaceVariable bleibt der exakte Ntuple-Name.
        for ending, replacement in (
            ("UP", "Up"),
            ("DOWN", "Down"),
            ("Up_2024", "_2024Up"),
            ("Down_2024", "_2024Down"),
        ):
            if histogram_name.endswith(ending):
                histogram_name = histogram_name[:-len(ending)] + replacement
                break

        if histogram_name in histogram_names:
            raise ValueError(f"Doppelter Systematikname: {histogram_name}")

        histogram_names.add(histogram_name)
        result.append(ReplaceVariable(histogram_name, native_name))

    return result
```

Die Funktion bekommt jetzt die tatsächlich vorhandenen Variationen übergeben. Sie enthält keine feste Auswahl einzelner Systematikgruppen mehr.

**2. In [produce_shapes_tauid_es.py](./smhtt_ul/shapes/produce_shapes_tauid_es.py:715) direkt unter**

```python
        if not args.skip_systematic_variations:
```

**diesen Block einfügen. Falls dort bereits mein vorheriger 2024-Block steht, ersetze ihn vollständig:**

```python
            if (
                args.era == "2024"
                and channel == "mt"
                and args.special_analysis == "TauID_ES"
            ):
                for process in sorted(simulatedProcsDS[channel] | embS):
                    units = nominals[args.era]["units"][channel][process]

                    if not units:
                        raise ValueError(
                            f"Keine Analyseeinheiten fuer {process}"
                        )

                    syst = variations.get_2024_mt_variations(
                        units[0].dataset.quantities_per_vars
                    )

                    logger.info(
                        f"2024: {process}: {len(syst)} native Variationen"
                    )
                    _book_histogram(
                        processes={process},
                        variations=syst,
                    )

                # Diese Gruppen entstehen aus Gewichtsformeln,
                # nicht aus bereits gespeicherten Ntuple-Shifts.
                _book_histogram(
                    processes={"ttt", "ttl", "ttj"} & procS,
                    variations=variations.top_pt,
                )
                _book_histogram(
                    processes=jetFakesDS[channel],
                    variations=variations.jet_to_tau_fake,
                )

                continue
```

Damit erhält jeder Prozess die Variationen **seines eigenen Datensatzes**. MC-Shifts werden dadurch nicht versehentlich auf Embedding angefordert. Das `continue` überspringt anschließend die alten Buchungen.

**3. Im CONTROL-Aufruf in [emb_tau_id_sfs_ul.sh](./smhtt_ul/tau_id_es_measurement/emb_tau_id_sfs_ul.sh:152) diese Zeile entfernen:**

```sh
            --skip-systematic-variations \
```

**4. Speichern, Syntax prüfen und starten:**

```sh
cd /work/skaiser/Embedding/SMHTT_UL/smhtt_ul

python3 -m py_compile config/shapes/variations.py shapes/produce_shapes_tauid_es.py
```

Wenn das ohne Fehler durchläuft:

```sh
sh run_control.sh
```

Nach euren aktuellen Branchlisten werden dabei gebucht:

- **156 native Variationen pro MC-Prozess.**
- **10 reguläre Variationen für Embedding.**
- Zusätzlich die bisherigen Top-\(p_T\)- und Jet→Tau-Fake-Gewichtsvariationen.

Die **400 vorhandenen Embedding-ES-Scanpunkte** werden separat über `ES_UP`, `ES_DOWN` und `TES_PRECISION` gesteuert. Bei beiden Grenzen `0.0` bleibt dieser Scan beim nominalen Energiepunkt.

Die zusätzlichen Histogramme stehen anschließend in `m_vis.root`. Die bisherigen Kontrollplots zeigen weiterhin nominal; auch der QCD-Abzug wird durch diese Änderung nicht automatisch für jede neue Variation wiederholt.

Geprüft sind Namen, vorhandene Branches, vollständige Up/Down-Paare und Syntax. Ein vollständiger ROOT-Lauf steht noch aus.

> macht es Probleme alle zu verwenden statt die 102 ?

**Für die reine Histogrammproduktion ist das grundsätzlich möglich.** Jede Variation erzeugt eigene Vorlagen; die nominalen Histogramme werden dadurch nicht verändert.

Die wichtigsten Folgen sind:

- **Mehr Rechenzeit und größere ROOT-Dateien.** Der neue Vorschlag bucht außerdem alle vorhandenen Variationen auf jedem passenden Datensatz.
- **Manche Vorlagen können identisch zum Nominalfall sein**, weil die jeweilige Variation auf einen bestimmten Prozess oder eine Kategorie keinen Einfluss hat.
- **Nicht alle Vorlagen sind unabhängige Unsicherheiten.** JES-Gesamtvariation und JES-Einzelquellen beschreiben beispielsweise zusammenhängende Effekte. Man darf sie später nicht einfach alle als unabhängige Beiträge zu einem Fehlerband addieren. [CMS-JES-Dokumentation](https://cds.cern.ch/record/1454659/files/DP2012_006.pdf)
- **Die QCD-Schätzung wird damit nicht automatisch für jede Variation neu berechnet.** Zunächst erzeugen wir die zusätzlichen direkten MC-/Embedding-Vorlagen.

**Bei unseren bisherigen Prüfungen fehlen für diesen Ansatz keine angeforderten Branches, und die Histogrammnamen kollidieren nicht.** Der vollständige ROOT-Lauf ist allerdings noch nicht getestet.

Für dein aktuelles Ziel — alle vorhandenen Vorlagen erzeugen und anschauen — ist die vollständige Buchung daher sinnvoll.

> wird das für run2 smart gelöst ? : **Nicht alle Vorlagen sind unabhängige Unsicherheiten.** JES-Gesamtvariation und JES-Einzelquellen beschreiben beispielsweise zusammenhängende Effekte. Man darf sie später nicht einfach alle als unabhängige Beiträge zu einem Fehlerband addieren. [CMS-JES-Dokumentation](https://cds.cern.ch/record/1454659/files/DP2012_006.pdf)

<details><summary>2 previous messages</summary>

> Ich prüfe, ob der Run-2-Ablauf JES-Gesamtvariation und Einzelquellen nur als Histogramme erzeugt oder sie auch gemeinsam als Unsicherheiten verwendet.
>
> <details><summary>Explored 6 files, 2 searches, ran a command</summary>
>
> - Ran `rg -n 'stat_error|errorband|setGraph|uncert|background|GetBinError|add_hist|hist.*error|h_total|total_bkg|totalbkg' plotting/plot_shapes_control_es_shifts.py Dumbledraw/dumbledraw/dumbledraw.py; nl -ba plotting/plot_shapes_control_es_shifts.py | sed -n '305,371p'; nl -ba plotting/plot_shapes_control_es_shifts.py | sed -n '430,490p'; python3 - <<'PY'
> from pathlib import Path
> for name in ['datacards','datacard_output','fitting']:
>  p=Path(name)
>  if p.is_dir(): print(name, ':', [x.name for x in p.iterdir()][:25])
> PY`
>
> <details><summary>Explored 6 files, 2 searches</summary>
>
> - Read `./config/shapes/variations.py`
> - Read `./shapes/produce_shapes_tauid_es.py`
> - Searched for `CMS_scale_j_Total|CMS_scale_j_Absolute|CMS_scale_j_|JES|jesUnc|uncertainty|syst.*band` in `fitting`
> - Read `./tau_id_es_measurement/emb_tau_id_sfs_ul.sh`
> - Searched for `groups_emb|groups_mc|freezeNuisanceGroups|freezeParameters|syst group|CMS_scale_j_Total|CMS_scale_j_` in `datacards`
> - Read `./datacards/produce_datacard.sh`
> - Read `./plotting/plot_shapes_control_es_shifts.py`
> - Read `./shapes/convert_to_synced_shapes.py`
>
> </details>
>
> </details>
</details>

**Bei der Histogrammproduktion macht der vorhandene Run-2-Code dasselbe: Er erzeugt JES-Gesamtvariation und Einzelquellen als getrennte Vorlagen.**

Das steht konkret hier:

- [variations.py, Zeile 495](./smhtt_ul/config/shapes/variations.py:495): `CMS_scale_j_Total`, anschließend die Einzelquellen.
- [produce_shapes_tauid_es.py, Zeile 730](./smhtt_ul/shapes/produce_shapes_tauid_es.py:730): Die gesamte Liste wird gebucht.

**Das Speichern beider Varianten zählt noch nichts doppelt.** Die Histogramme sind zunächst alternative Vorlagen. Eine automatische Entscheidung „Total oder Einzelquellen“ findet in diesem Schritt nicht statt.

Für die spätere Verwendung gibt es einen Hinweis: Die alten [2018-Gruppenlisten](./smhtt_ul/fitting/groups_mc.txt:2) enthalten JES-Einzelquellen, aber keine `CMS_scale_j_Total`. Diese Listen allein beweisen jedoch nicht, welche Quellen tatsächlich im Fit aktiviert wurden. Deshalb kann ich nicht sicher behaupten, dass der damalige Fit das korrekt ausgewählt hat.

**Für eure jetzigen Kontrollplots entsteht dadurch keine Doppelzählung:** Der Plotcode verwendet nominale Histogramme und zeigt ein statistisches Fehlerband. Er addiert die gespeicherten Systematikvorlagen nicht automatisch dazu.

Alle Vorlagen für 2024 zu erzeugen ist daher mit diesem Run-2-Prinzip vereinbar.

> Okay erkläre mir was der Code jetzt anders macht als dein Vorschlag zuvor

**Der Unterschied liegt darin, wie die Variationen ausgewählt und den Prozessen zugeordnet werden.** Ich vergleiche hier die beiden vorgeschlagenen Codevarianten.

| | Vorheriger Vorschlag | Neuer Vorschlag |
|---|---|---|
| Auswahl | Feste Liste mit 102 ausgewählten Shift-Namen | Alle vorhandenen Shift-Namen des jeweiligen Datensatzes |
| Quelle der Namen | Von uns eingetragene Gruppen | `dataset.quantities_per_vars` aus der Ntuple-Validierung |
| Prozesszuordnung | Jede Gruppe ausdrücklich bestimmten Prozessen zugeordnet | Jeder Prozess erhält alle Shifts seines Datensatzes |
| Embedding | Keine zusätzlichen nativen EMB-Systematiken im 102er-Block | Alle 10 vorhandenen regulären EMB-Variationen |
| EMB-ES-Scanpunkte | Separat behandelt | Weiterhin separat behandelt |

Im neuen Code ist diese Stelle entscheidend:

```python
syst = variations.get_2024_mt_variations(
    units[0].dataset.quantities_per_vars
)
```

Sie bedeutet: **„Nimm die Variationen, die dieser Datensatz tatsächlich besitzt.“**

Anschließend:

```python
_book_histogram(
    processes={process},
    variations=syst,
)
```

Das erzeugt die zusätzlichen Histogramme für genau diesen Prozess.

Ein konkretes Beispiel ist die **Myon-ID**:

- Im 102er-Vorschlag wurden dafür keine zusätzlichen Histogramme gebucht.
- Im neuen Vorschlag entstehen auch die vorhandenen statistischen und systematischen Myon-ID-Up/Down-Histogramme.

**Es werden aber nicht bloß 54 Namen ergänzt.** Auch die bisher ausgewählten Variationen werden jetzt auf allen Prozessen des jeweiligen Datensatzes gebucht. Beispielsweise bekommt damit auch ein Jet-Fake-Prozess die vorhandenen TauID-Variationen. Falls diese dort keinen Effekt haben, kann das zusätzliche Histogramm identisch zum nominalen sein.

Die nominalen Schnitte und Gewichte bleiben gleich. Ebenso werden Top-\(p_T\) und Jet→Tau-Fake weiterhin separat über ihre bisherigen Gewichtsformeln gebucht.

Der neue Code erzeugt damit **mehr und möglicherweise auch redundante Vorlagen**, erfüllt aber deinen Wunsch, zunächst alle gespeicherten Systematikvariationen als Histogramme verfügbar zu haben. Die QCD-Schätzung wird dabei weiterhin nicht automatisch für jede neue Variation wiederholt.

> also beinhaltet sie auch alle Systematiken, die vorher geschrieben werdern würden

**Ja — alle Systematikvorlagen aus meinem vorherigen 2024-Vorschlag werden auch im neuen Vorschlag gebucht:**

- Die bisherigen **102 nativen MC-Variationen**.
- Zusätzlich die übrigen **54 verfügbaren MC-Variationen**.
- Weiterhin die **Top-\(p_T\)- und Jet→Tau-Fake-Variationen** aus Gewichtsformeln.
- Zusätzlich die **10 regulären Embedding-Variationen**.

Der neue Vorschlag erweitert also den bisherigen Umfang. Die Embedding-ES-Scanpunkte bleiben separat über `ES_UP` und `ES_DOWN` gesteuert.

Das bezieht sich auf den vorherigen **2024-Vorschlag**; alte Run-2-Variationen ohne entsprechenden Branch in euren Ntuples werden dadurch nicht erzeugt.

> was meinst du damit : Weiterhin die **Top-\\(p_T\\)- und Jet→Tau-Fake-Variationen** aus Gewichtsformeln

<details><summary>2 previous messages</summary>

> Ich schaue die beiden Gewichtsformeln nach und zeige dir, was sie pro Ereignis verändern.
>
> <details><summary>Explored 2 files, 2 searches</summary>
>
> - Searched for `^top_pt =|^jet_to_tau_fake =` in `variations.py`
> - Searched for `^class SquareWeight|^class RemoveWeight|^class AddWeight` in `variations.py`
> - Read `./config/shapes/process_selection.py`
> - Read `./shapes/produce_shapes_tauid_es.py`
>
> </details>
</details>

Damit meine ich: **SMHTT erzeugt diese zusätzlichen Histogramme, indem es Ereignisgewichte selbst verändert.** Dafür braucht es keine zusätzlichen `__Up`-/`__Down`-Branches aus CROWN.

**1. Top-\(p_T\)-Variation**

Für \(t\bar t\)-MC wird bereits nominal der Faktor `topPtReweightWeight` angewandt. In [variations.py](./smhtt_ul/config/shapes/variations.py:1215) steht:

```python
SquareWeight("CMS_htt_ttbarShapeUp", "topPtReweightWeight")
RemoveWeight("CMS_htt_ttbarShapeDown", "topPtReweightWeight")
```

Wenn wir die übrigen Gewichte mit \(W\) und diesen Faktor mit \(w_\text{top}\) bezeichnen:

| Histogramm | Ereignisgewicht |
|---|---|
| Nominal | \(W \times w_\text{top}\) |
| Up | \(W \times w_\text{top}^{2}\) |
| Down | \(W\), also ohne diese Korrektur |

Damit wird die Auswirkung einer stärkeren beziehungsweise ausgeschalteten Top-\(p_T\)-Korrektur untersucht.

**2. Jet→Tau-Fake-Variation**

Hier wird ein zusätzlicher Faktor angewandt, um die Modellierung von Jets zu variieren, die als Tau rekonstruiert werden. Die Formeln stehen in [variations.py](./smhtt_ul/config/shapes/variations.py:760):

```python
# Up
max(1.0 - pt_2 * 0.002, 0.6)

# Down
min(1.0 + pt_2 * 0.002, 1.4)
```

Für einen Kandidaten mit `pt_2 = 50` GeV ergibt das:

| Histogramm | Zusätzlicher Faktor |
|---|---:|
| Nominal | 1,00 |
| Up | 0,90 |
| Down | 1,10 |

Das Ereignis zählt im entsprechenden Histogramm also beispielsweise mit **10 % weniger oder mehr Gewicht**. Die Namen `Up` und `Down` garantieren dabei nicht, dass die Ereigniszahl entsprechend steigt oder fällt.

**Diese beiden Rezepte stammen aus eurem bestehenden SMHTT-Code.** Wenn wir nur die gespeicherten Ntuple-Shifts auslesen, kommen sie nicht automatisch mit. Deshalb stehen dafür weiterhin zwei zusätzliche Buchungsaufrufe im vorgeschlagenen Code.

> das passiert schon für Run2 ?

**Ja. Beide Variationen sind bereits im bisherigen Run-2-Ablauf enthalten:**

- **Top-\(p_T\):** Das vorhandene Gewicht wird für die Up-Vorlage quadriert und für Down entfernt.
- **Jet→Tau-Fake:** Die zusätzlichen \(p_T\)-abhängigen Faktoren werden auf die entsprechende Hintergrundgruppe angewandt.

Die zusätzlichen Histogramme werden erzeugt, wenn die Systematikproduktion aktiviert ist — also **ohne** `--skip-systematic-variations`.

Für unseren 2024-Vorschlag übernehmen wir diese bestehenden Rezepte; ich habe sie nicht neu eingeführt.

> hab ich alles erfolgreich abgeändert ? Was muss ich tun für neue Produktion ?

<details><summary>4 previous messages</summary>

> Ich prüfe deine gespeicherten Änderungen, die Syntax und die Einstellungen in `run_control.sh`. Danach gebe ich dir den Startbefehl und die Ausgabepfade für den neuen Lauf.
>
> <details><summary>Ran 3 commands</summary>
>
> - Ran `python3 - <<'PY'
> from pathlib import Path
> for folder in ['config/gof_binning','validation_database','output/plots','output/shapes_ctrl/tauid_2024C_mt_all_revised_v2']:
>  p=Path(folder)
>  if p.is_dir():
>   print(folder)
>   print('\n'.join('  '+q.name for q in p.iterdir() if 'try' in q.name.lower() or '2024' in q.name or 'syst' in q.name.lower()))
> PY`
> - Ran `nl -ba run_control.sh | sed -n '1,60p'; nl -ba run_binning.sh | sed -n '8,18p'; nl -ba run_xsec.sh | sed -n '8,14p'; nl -ba tau_id_es_measurement/emb_tau_id_sfs_ul.sh | sed -n '129,170p'; nl -ba utils/setup_ul_samples.sh | sed -n '1,17p'; nl -ba utils/setup_shapes.sh | sed -n '11,18p'; sh -n run_control.sh; bash -n tau_id_es_measurement/emb_tau_id_sfs_ul.sh`
> - Ran `nl -ba config/shapes/variations.py | sed -n '1,100p'; nl -ba shapes/produce_shapes_tauid_es.py | sed -n '710,790p'; rg -n 'get_2024_mt_variations|skip-systematic-variations|native Variationen' config/shapes/variations.py shapes/produce_shapes_tauid_es.py tau_id_es_measurement/emb_tau_id_sfs_ul.sh; git -c safe.directory=/home/sebastian/mnt/work/Embedding/SMHTT_UL/smhtt_ul diff --stat -- config/shapes/variations.py shapes/produce_shapes_tauid_es.py tau_id_es_measurement/emb_tau_id_sfs_ul.sh; python3 - <<'PY'
> import ast
> from pathlib import Path
> for file in ['config/shapes/variations.py','shapes/produce_shapes_tauid_es.py']:
>  ast.parse(Path(file).read_text(),filename=file)
>  print('Syntax OK:',file)
> PY`
>
> </details>
>
> Die beiden Python-Blöcke sind korrekt eingefügt und syntaktisch gültig. Eine Einstellung fehlt noch: Im CONTROL-Aufruf steht weiterhin `--skip-systematic-variations`. Damit würde der Lauf die neuen Buchungen noch überspringen. Ich prüfe abschließend die Namen gegen die vorhandenen Validierungsdateien.
>
> <details><summary>Ran a command</summary>
>
> - Ran `python3 -u - <<'PY'
> import ast
> from pathlib import Path
> import yaml
>
> class Replacement:
>  def __init__(self,name,variation): self.name=name; self.variation=variation
>
> path=Path('config/shapes/variations.py')
> tree=ast.parse(path.read_text())
> fn=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='get_2024_mt_variations')
> scope={'ReplaceVariable':Replacement}
> exec(compile(ast.Module(body=[fn],type_ignores=[]),str(path),'exec'),scope)
> for sample in ['DY','TT','ST','VV','W','EMB']:
>  doc=yaml.safe_load(Path(f'validation_database/Second_try_Run3_2024C/2024_mt_{sample}.yaml').read_text())
>  native=doc.get('quantities_per_vars',{})
>  if len(native)==1 and isinstance(next(iter(native.values())),dict): native=next(iter(native.values()))
>  result=scope['get_2024_mt_variations'](native)
>  assert {x.variation for x in result}=={s for s in native if not s.startswith('EMBtauESshift_')}
>  assert len({x.name for x in result})==len(result)
>  assert all(x.name.endswith(('Up','Down')) for x in result)
>  assert all(f'{q}__{x.variation}' in doc['varset'] for x in result for q in native[x.variation])
>  pairs={}
>  for x in result:
>   direction='Down' if x.name.endswith('Down') else 'Up'
>   pairs.setdefault(x.name[:-len(direction)],set()).add(direction)
>  assert all(v=={'Up','Down'} for v in pairs.values())
>  print(f'{sample}: {len(result)} Variationen, alle Eingabebranches und Paare vorhanden, keine Namenskollision')
> PY`
>
> </details>
</details>

**Fast alles ist korrekt geändert.** Die Python-Blöcke passen, die Syntaxprüfung besteht. Gegen eure Validierungsdateien geprüft: **156 Variationen je MC-Gruppe und 10 für Embedding**, mit vorhandenen Branches, vollständigen Up/Down-Paaren und ohne Namenskollisionen.

**Eine Einstellung fehlt noch:**

1. Entferne in [emb_tau_id_sfs_ul.sh, Zeile 152](./smhtt_ul/tau_id_es_measurement/emb_tau_id_sfs_ul.sh:152) diese komplette Zeile:

   ```sh
               --skip-systematic-variations \
   ```

   Aktuell würde sie deine neuen Systematikbuchungen noch überspringen.

2. Für eine **separate neue Histogrammproduktion** setze in [run_control.sh](./smhtt_ul/run_control.sh:11):

   ```sh
   NTUPLETAG="tauid_2024C_mt_all_revised_v2"
   TAG="Second_try_Run3_2024C_allSyst"
   BIN_TAG="Second_try_Run3_2024C"
   ```

   So verwendest du das vorhandene Binning und einen neuen Ausgabenamen. Der neue `TAG` legt auch neue Validierungsdateien an.

3. Speichern und starten:

   ```sh
   cd /work/skaiser/Embedding/SMHTT_UL/smhtt_ul
   sh run_control.sh
   ```

   Die vorhandenen XSEC-Friends werden weiterverwendet.

Im Log sollten beispielsweise Meldungen erscheinen wie:

```text
2024: ztt: 156 native Variationen
2024: emb: 10 native Variationen
```

Die Histogramme liegen danach unter:

```text
output/shapes_ctrl/tauid_2024C_mt_all_revised_v2/2024-Second_try_Run3_2024C_allSyst/Tight/VVLoose/mt/m_vis.root
```

Die nominalen Kontrollplots unter:

```text
output/plots/Second_try_Run3_2024C_allSyst/shapes_ctrl/Tight/VVLoose/
```

Ein vollständiger ROOT-Lauf wurde hier noch nicht ausgeführt.

> Auf welche Skripte und welche files greift shapes/produce_shapes_tauid_es.py, was macht es genau und was machen die files auf die es zugreift, ich will für alles eine Zusammenfassung

<details><summary>4 previous messages</summary>

> Ich verfolge den aktuellen Aufruf von `produce_shapes_tauid_es.py` durch den Code. Daraus erstelle ich dir eine Übersicht über die Eingaben, die beteiligten Dateien und den Ablauf bis zur fertigen ROOT-Datei.
>
> <details><summary>Explored 6 files, a list</summary>
>
> - Read `./shapes/produce_shapes_tauid_es.py`
> - Read `./shapes/produce_shapes_tauid_es.py`
> - Read `./shapes/utils.py`
> - Read `./tau_id_es_measurement/emb_tau_id_sfs_ul.sh`
> - Read `./run_control.sh`
> - Read `./config/logging_setup_configs.py`
> - Listed files in `shapes`
>
> </details>
>
> Eine wichtige Besonderheit ist aufgefallen: Der Python-Produzent erzeugt aktuell 14 Kategorien, obwohl die Shell nur neun davon fürs Binning und Plotten anfordert. Außerdem erzeugt das Python-Skript zunächst die Histogramme; QCD-Schätzung und Zeichnen der Plots starten danach als eigene Programme im Shellskript.
>
> <details><summary>Explored 8 files</summary>
>
> - Read `./shapes/produce_shapes_tauid_es.py`
> - Read `./ntuple_processor/__init__.py`
> - Read `./ntuple_processor/run.py`
> - Read `./config/shapes/control_binning.py`
> - Read `./config/shapes/channel_selection.py`
> - Read `./config/shapes/process_selection.py`
> - Read `./shapes/utils.py`
> - Read `./config/shapes/process_selection.py`
>
> </details>
</details>

**`produce_shapes_tauid_es.py` macht aus euren CROWN-Ereignissen gewichtete Histogramme.** Es wählt Ereignisse aus, ordnet sie Prozessen und Kategorien zu und erzeugt nominale sowie variierte Vorlagen in einer ROOT-Datei.

Ich beziehe mich auf deinen aktuellen Lauf: **2024, Kanal `mt`, Analyse `TauID_ES`, Produktion `all_revised_v2`, alle vorhandenen Systematiken.**

```mermaid
flowchart TD
    A["run_control.sh"] --> B["emb_tau_id_sfs_ul.sh: CONTROL"]
    B --> C["produce_shapes_tauid_es.py"]
    D["Konfigurationen: Samples, Schnitte, Gewichte, Binning, Variationen"] --> C
    E["CROWN-Ntuples und XSEC-Friends"] --> C
    C --> F["ntuple_processor und ROOT"]
    F --> G["m_vis.root"]
    G -. "danach im Shellskript" .-> H["do_estimations.py: QCD ergänzen"]
    H --> I["plot_shapes_control_es_shifts.py: Plots"]
```

**Die Shellskripte legen fest, womit der Produzent startet.** Sie werden nicht vom Python-Produzenten aufgerufen, sondern bereiten seinen Aufruf vor.

| Datei | Aufgabe |
|---|---|
| [run_control.sh](./smhtt_ul/run_control.sh:9) | Setzt Era, Ntuple-Produktion, Ausgabe-Tag, Binning-Tag, Working Points und ES-Grenzen. Startet den CONTROL-Block. |
| [emb_tau_id_sfs_ul.sh](./smhtt_ul/tau_id_es_measurement/emb_tau_id_sfs_ul.sh:129) | Ruft nacheinander Histogrammproduktion, QCD-Schätzung und Plotter auf. |
| [utils/setup_root.sh](./smhtt_ul/utils/setup_root.sh) | Lädt die ROOT-/Python-Umgebung. |
| [utils/setup_ul_samples.sh](./smhtt_ul/utils/setup_ul_samples.sh:6) | Baut die dCache-Pfade zu Ntuples und XSEC-Friends aus `NTUPLETAG`. |
| [utils/setup_shapes.sh](./smhtt_ul/utils/setup_shapes.sh:12) | Baut den Ausgabeordner und den Namen `m_vis.root`. |

Dein aktueller Aufruf verwendet:

```text
NTUPLETAG: tauid_2024C_mt_all_revised_v2
TAG:       Second_try_Run3_2024C_allSyst
BIN_TAG:   Second_try_Run3_2024C
WPs:       Tight / VVLoose / Tight
ES-Scan:   0.0 bis 0.0
```

**Im Python-Skript läuft die Verarbeitung in diesen Schritten ab:**

1. **Argumente einlesen.**
   `parse_arguments()` übernimmt die Angaben aus dem Shell-Aufruf: Eingabepfade, Era, Working Points, Variable, Binning-Tag und Systematikoptionen.

2. **Samples und ROOT-Dateien finden.**
   Die Samplekonfiguration bestimmt, welche Produktionen zusammengehören. Der Ntuple-Leser findet deren Dateien und passende Friends.

3. **Auswahl und Gewichte zusammensetzen.**
   Der Code entscheidet, welche Ereignisse verwendet werden und mit welchem Gewicht sie zählen.

4. **Prozesse und Kategorien bilden.**
   Beispielsweise wird DY in `ztt`, `zl` und `zj` aufgeteilt. Für jeden Prozess werden die Kategorien angelegt.

5. **Histogrammaufträge buchen.**
   Zunächst nominal und für die Kontrollregionen, anschließend für die Systematiken.

6. **Gemeinsame Berechnungen zusammenfassen.**
   Der Code organisiert die Aufträge so, dass gleiche Eingaben und Rechenschritte gemeinsam verarbeitet werden können.

7. **Ereignisse lesen, Histogramme füllen und speichern.**
   ROOT führt die eigentliche Verarbeitung aus und schreibt die Ergebnisse.

**Welche Samples geladen werden, steht in der tatsächlich importierten Sampledatei.**

[config/shapes/file_names_2024C_revised.py](./smhtt_ul/config/shapes/file_names_2024C_revised.py:80) ordnet die Samplenamen diesen Gruppen zu:

| Gruppe | Inhalt |
|---|---|
| `data` | Muon0 und Muon1 aus 2024C |
| `EMB` | `Run2024_MuTauEmbedding` |
| `DY` | Drell–Yan-MC |
| `TT` | Top-Paar-MC |
| `ST` | Single-Top-MC |
| `VV` | Diboson-MC |
| `W` | W+Jets-MC |

**`file_names_2024C.py` wird von diesem Produzenten aktuell nicht verwendet.** Entscheidend ist die Datei mit `_revised`.

Die Eingabedateien liegen nach diesem Schema auf dCache:

```text
.../tauid_2024C_mt_all_revised_v2/CROWNRun/
    2024/<Samplenick>/mt/<Datei>.root
```

Dazu kommen für MC die Friends:

```text
.../tauid_2024C_mt_all_revised_v2/CROWNFriends/xsec/
    2024/<Samplenick>/mt/<Datei>.root
```

Die Zuordnung übernimmt [shapes/utils.py](./smhtt_ul/shapes/utils.py:110). Dort werden XSEC-Friends für **Daten und Embedding herausgefiltert**. Für MC liefern sie Wirkungsquerschnitt und Generator-Normierungsfaktoren.

Der Produzent liest dabei bereits fertige CROWN-Ergebnisse. **Er führt CROWN nicht erneut aus und liest auch nicht erneut die CROWN-Korrektur-JSONs oder KingMakers `datasets.json`.**

**Die physikalischen Einstellungen kommen aus diesen Dateien:**

| Datei | Was sie festlegt |
|---|---|
| [channel_selection.py](./smhtt_ul/config/shapes/channel_selection.py:280) | Gemeinsame Ereignisschnitte für den Kanal: Ladungen, Trigger, Impulse, Isolation, Vetos und Tau-Working-Points. |
| [process_selection.py](./smhtt_ul/config/shapes/process_selection.py:49) | Prozessabhängige Auswahl und Ereignisgewichte, einschließlich MC-Luminosität und Embedding-Gewichten. |
| [tauid_measurement_binning.py](./smhtt_ul/config/shapes/tauid_measurement_binning.py:12) | Kategorien, deren Schnitte, die Histogrammvariable und das Laden der Bin-Grenzen. |
| [binning_2024_mt_Second_try_Run3_2024C.yaml](./smhtt_ul/config/gof_binning/binning_2024_mt_Second_try_Run3_2024C.yaml) | Die zuvor berechneten Bin-Grenzen je Kategorie. |
| [control_binning.py](./smhtt_ul/config/shapes/control_binning.py:87) | Standard-Binning als Ersatz, falls eine Kategorie keine eigenen YAML-Bin-Grenzen hat. |

Die gemeinsame Auswahl verlangt aktuell unter anderem:

- entgegengesetzte Ladungen: \(q_\mu q_\tau<0\);
- Myon-\(p_T>26\) GeV und Tau-\(p_T>20\) GeV;
- den Single-Muon-Trigger `trg_single_mu24`;
- Myon-Isolation `<0.15` und `mt_1<65` GeV;
- die Tau-WPs `Tight`, `VVLoose`, `Tight`;
- die vorgesehenen Leptonvetos und Tau-Zerfallsmodi.

**Schnitte bestimmen, ob ein Ereignis verwendet wird. Gewichte bestimmen, wie stark es zählt.**

Für MC enthält das Gewicht unter anderem die Normierung auf **7,25 fb⁻¹**, Wirkungsquerschnitt/Generator-Normierung sowie Pileup-, ID-, Isolations- und Triggerfaktoren.

Embedding verwendet seine Embedding-Selektionsgewichte und Myon-Korrekturen, aber keinen MC-Luminositäts-/XSEC-Faktor. Weil du `--apply-tauid` nicht setzt, wird der zusätzliche nominale **Embedding-TauID-SF** nicht angewandt. Die WP-Schnitte gelten trotzdem.

Die Prozessaufteilung geschieht ebenfalls hier. Aus denselben DY-Dateien entstehen beispielsweise:

```text
DY → ztt, zl, zj
```

`ztt` erhält die Auswahl für das echte Tau-Paar, `zj` die Jet-Fake-Auswahl und `zl` die verbleibende entsprechende Komponente. TT, ST und VV werden analog in ihre T-/L-/J-Komponenten aufgeteilt. Der Produzent schreibt sowohl MC-`ztt` als auch `emb`; der spätere Plotter entscheidet, welche Beschreibung dargestellt wird.

**Bei deinen Kategorien gibt es eine wichtige Besonderheit: Der Produzent erzeugt aktuell 14 Kategorien.**

In `tauid_measurement_binning.py` sind aktiv:

```text
DM0, DM1, DM1011

DM0/DM1/DM10/DM11/DM1011 jeweils:
    PT20_40
    PT40_200

Inclusive
```

Die Shellliste `all_categories` enthält dagegen neun Kategorien. Sie steuert den BINNING-Aufruf und die anschließenden Plot-Aufrufe, **wird aber nicht als Kategorienfilter an den Histogrammproduzenten übergeben**.

Deshalb bekommen die zusätzlichen fünf Kategorien derzeit das Standard-Binning: **24 `m_vis`-Bins von 30 bis 150 GeV**. Ein Ereignis kann außerdem mehrere dieser Kategoriehistogramme füllen, etwa `Inclusive`, `DM0` und `DM0_PT20_40`.

Obwohl der Shellmodus `CONTROL` heißt, setzt er nicht die Python-Flag `--control-plots`. Dein Aufruf verwendet daher die spezielle `TauID_ES`-Kategorisierung über `get_analysis_units()`.

**Die Variationen und Kontrollregionen stehen in [config/shapes/variations.py](./smhtt_ul/config/shapes/variations.py:27).**

Diese Datei liefert:

- `same_sign`: ersetzt die OS-Auswahl durch gleiche Ladungen;
- `anti_iso_lt_no_ff`: erzeugt die vorgesehene Region mit nicht bestandenem Tight-, aber bestandenem VLoose-Tau-WP;
- `get_2024_mt_variations()`: liefert alle gespeicherten regulären Shifts des jeweiligen Datensatzes;
- die zusätzlichen Top-\(p_T\)- und Jet→Tau-Fake-Gewichtsrezepte.

Die SS-/AntiIso-Histogramme bereiten die Hintergrundschätzung vor. Sie sind keine normalen Up/Down-Unsicherheiten.

Aktuell werden **156 native Variationen je MC-Datensatz und 10 für Embedding** angefordert. Die Embedding-ES-Scanpunkte behandelt der Produzent separat über Hilfsfunktionen in `shapes/utils.py`. Bei deinen ES-Grenzen `0.0/0.0` entstehen daraus keine zusätzlichen Scanpunkte.

**Die eigentliche Arbeit übernimmt anschließend `ntuple_processor`:**

| Datei | Aufgabe |
|---|---|
| [booking.py](./smhtt_ul/ntuple_processor/booking.py:319) | Findet ROOT-Dateien, ordnet Friends zu und liest oder erzeugt Validierungsinformationen. Baut außerdem Datasets und Histogrammaufträge. |
| [utils/_booking.py](./smhtt_ul/ntuple_processor/utils/_booking.py:102) | Definiert Grundbausteine wie `Dataset`, `Cut`, `Weight`, `Selection` und `Histogram`. |
| [variations.py](./smhtt_ul/ntuple_processor/variations.py:54) | Setzt Variationsanweisungen um: kopiert einen Auftrag und ersetzt betroffene Variablen durch ihre `__Shift`-Branches beziehungsweise verändert Gewichte. |
| [optimization.py](./smhtt_ul/ntuple_processor/optimization.py:72) | Fasst gemeinsame Berechnungsschritte zusammen. |
| [run.py](./smhtt_ul/ntuple_processor/run.py:168) | Liest die Ereignisse mit ROOT, wendet Schnitte an, multipliziert Gewichte, füllt Histogramme und schreibt die ROOT-Datei. |

Ein einzelner Auftrag — eine `Unit` — bedeutet beispielsweise:

> Nimm die DY-Dateien, wähle `ztt` und Kategorie `DM0`, verwende diese Gewichte und fülle `m_vis` mit diesen Bin-Grenzen.

Für einen Bin wird berechnet:

\[
H_i=\sum_{\text{ausgewählte Ereignisse in Bin }i} w_\text{Ereignis}.
\]

Datenereignisse zählen dabei normalerweise mit Gewicht 1.

Die Validierungsinformationen werden unter folgendem Pfad gelesen oder angelegt:

```text
validation_database/Second_try_Run3_2024C_allSyst/
    2024_mt_<Samplegruppe>.yaml
```

Darin stehen Dateipfade, Branchlisten, Friends und vorhandene Variationen. Die aktuelle Produktion liest die Ntuples über XRootD; der optionale lokale `/ceph`-Dateicache ist hier nicht aktiviert.

**Am Ende entstehen diese Dateien:**

| Ausgabe | Inhalt |
|---|---|
| `m_vis.root` | Nominale Histogramme, Kontrollregionshistogramme und Systematikvorlagen. |
| Validierungs-YAMLs | Informationen über die eingelesenen Dateien und Branches. |
| `routine_output.log` | Das aktuell tatsächlich verwendete Standardlog, zusätzlich zur Konsolenausgabe. |

Deine ROOT-Ausgabe lautet:

```text
output/shapes_ctrl/tauid_2024C_mt_all_revised_v2/
2024-Second_try_Run3_2024C_allSyst/Tight/VVLoose/mt/m_vis.root
```

**Danach startet das Shellskript zwei weitere Programme:**

| Datei | Aufgabe |
|---|---|
| [shapes/do_estimations.py](./smhtt_ul/shapes/do_estimations.py) | Berechnet mit `--do-qcd` den QCD-Hintergrund aus den vorbereiteten Kontrollhistogrammen und ergänzt die ROOT-Datei. Dafür wird unter anderem [estimations/qcd.py](./smhtt_ul/shapes/estimations/qcd.py) verwendet. |
| [plot_shapes_control_es_shifts.py](./smhtt_ul/plotting/plot_shapes_control_es_shifts.py) | Liest die Histogramme und zeichnet PNG-/PDF-Kontrollplots. |

Diese beiden Schritte gehören zum CONTROL-Ablauf, werden aber nicht von `produce_shapes_tauid_es.py` selbst ausgeführt.

**Weitere importierte Dateien haben in deinem aktuellen Aufruf keine aktive fachliche Aufgabe:**

| Datei | Vorgesehene Verwendung |
|---|---|
| [category_selection.py](./smhtt_ul/config/shapes/category_selection.py) | Allgemeine Kategorisierung; der importierte Standard wird hier nicht verwendet. |
| [gof_binning.py](./smhtt_ul/config/shapes/gof_binning.py) | Binning für den alternativen GoF-Pfad. |
| [taues_measurement_binning.py](./smhtt_ul/config/shapes/taues_measurement_binning.py) | Kategorisierung für die separate Analyseoption `TauES`. |
| [signal_variations.py](./smhtt_ul/config/shapes/signal_variations.py) | Signal-Systematiken; die entsprechenden Buchungen sind hier auskommentiert. |
| [ntuple_processor_config_helper.py](./smhtt_ul/config/shapes/ntuple_processor_config_helper.py) und [helper_collection.py](./smhtt_ul/config/helper_collection.py) | Konfigurations-/YAML-Helfer; die hier importierten Helfer werden aktuell nicht aufgerufen. |

Die Datei liefert damit die **Histogrammvorlagen für eure Messung**. Die eigentliche Bestimmung der TauID-SFs und der Energieskala findet in diesem Schritt noch nicht statt.

> was meinst du damit : Die gemeinsame Auswahl verlangt aktuell unter anderem:
>
> - entgegengesetzte Ladungen: \\(q\_\mu q\_\tau<0\\);
> - Myon-\\(p_T>26\\) GeV und Tau-\\(p_T>20\\) GeV;
> - den Single-Muon-Trigger `trg_single_mu24`;
> - Myon-Isolation `<0.15` und `mt_1<65` GeV;
> - die Tau-WPs `Tight`, `VVLoose`, `Tight`;
> - die vorgesehenen Leptonvetos und Tau-Zerfallsmodi.

Damit meine ich **die Filter für deine nominalen μτ-Histogramme**. Ein Ereignis wird nur berücksichtigt, wenn es **alle diese Grundbedingungen gleichzeitig** erfüllt. Daten, MC und Embedding bekommen diese gemeinsame Grundauswahl.

1. **Entgegengesetzte Ladungen: \(q_\mu q_\tau<0\)**
   Das Myon und der Tau-Kandidat müssen unterschiedliche Ladungen haben: beispielsweise \(\mu^+\) und \(\tau^-\). Das passt zum gesuchten Tau-Paar-Signal.

2. **Myon-\(p_T>26\) GeV und Tau-\(p_T>20\) GeV**
   Beide Kandidaten müssen genügend Impuls quer zur Strahlrichtung besitzen. Ein Ereignis mit Myon-\(p_T=25\) GeV fällt beispielsweise durch diese Auswahl.

3. **Single-Muon-Trigger `trg_single_mu24`**
   Das Ereignis muss die in CROWN definierte Myon-Triggerbedingung erfüllen. Im Ntuple wird dafür ein Ja/Nein-Flag geprüft:

   ```cpp
   trg_single_mu24 > 0.5
   ```

4. **Myon-Isolation `<0.15` und `mt_1<65` GeV**
   Die Isolation beschreibt, wie viel weitere Teilchenaktivität um das Myon liegt. Die Auswahl verlangt ein relativ isoliertes Myon und unterdrückt damit unter anderem Myonen aus Jets.

   `mt_1` ist die transversale Masse aus Myon und fehlendem Transversalimpuls. Die Grenze von 65 GeV unterdrückt insbesondere W+Jets-Hintergrund.

5. **Tau-Working-Points**
   Der Tau-Kandidat muss gleichzeitig bestehen:

   ```text
   Tight   gegen Jets
   VVLoose gegen Elektronen
   Tight   gegen Myonen
   ```

   Damit werden Kandidaten unterdrückt, die eigentlich Jets, Elektronen oder Myonen sind.

6. **Leptonvetos und Zerfallsmodi**
   Ereignisse mit zusätzlichen Leptonen, die die jeweiligen Veto-Kriterien erfüllen, werden ausgeschlossen. Außerdem werden nur Tau-Kandidaten mit den rekonstruierten Zerfallsmodus-Codes **0, 1, 10 oder 11** zugelassen.

Nach dieser Grundauswahl kommen noch die **Prozess- und Kategoriebedingungen**, beispielsweise `DM0_PT20_40`.

Für die zusätzlichen **SS- und AntiIso-Kontrollhistogramme** ersetzt der Code gezielt einzelne Grundbedingungen: bei SS etwa entgegengesetzte durch gleiche Ladungen. Diese Kontrollregionen dienen der Hintergrundschätzung.

> wo steht das ?

<details><summary>2 previous messages</summary>

> Ich suche dir die genauen Stellen in deiner aktuellen `channel_selection.py` heraus.
>
> <details><summary>Explored 3 files</summary>
>
> - Read `./config/shapes/channel_selection.py`
> - Read `./shapes/produce_shapes_tauid_es.py`
> - Read `./config/shapes/variations.py`
>
> </details>
</details>

**In [config/shapes/channel_selection.py](./smhtt_ul/config/shapes/channel_selection.py:280), in der Funktion `channel_selection()`.**

Für deinen Aufruf `TauID_ES`, Kanal `mt`, sind diese Stellen relevant:

| Bedingung | Stelle |
|---|---|
| Entgegengesetzte Ladungen | [Zeile 12](./smhtt_ul/config/shapes/channel_selection.py:12) |
| Tau-Zerfallsmodi 0, 1, 10, 11 | [Zeile 285](./smhtt_ul/config/shapes/channel_selection.py:285) |
| Leptonvetos | [Ab Zeile 287](./smhtt_ul/config/shapes/channel_selection.py:287) |
| Die drei Tau-Working-Points | [Ab Zeile 290](./smhtt_ul/config/shapes/channel_selection.py:290) |
| Myon-Isolation `<0.15` | [Zeile 293](./smhtt_ul/config/shapes/channel_selection.py:293) |
| `mt_1<65` | [Zeile 294](./smhtt_ul/config/shapes/channel_selection.py:294) |
| \(p_T\)-Grenzen und Trigger für 2024 | [Ab Zeile 326](./smhtt_ul/config/shapes/channel_selection.py:326) |

Der letzte Block lautet:

```python
elif era == "2024":
    cuts["trg_selection"] = """(
        (pt_2 > 20) &&
        (pt_1 > 26) &&
        (trg_single_mu24 > 0.5)
    )"""
```

Dabei bezeichnet **`1` das Myon und `2` den Tau-Kandidaten**.

Aufgerufen wird die Auswahl in [produce_shapes_tauid_es.py, Zeile 300](./smhtt_ul/shapes/produce_shapes_tauid_es.py:300). Anschließend wird sie den einzelnen Prozessen als gemeinsame Grundauswahl hinzugefügt.

> Fasse bitte physikalisch zusammen was der control Befehl macht und was die Details sind

<details><summary>2 previous messages</summary>

> Ich fasse den aktuellen CONTROL-Lauf physikalisch zusammen und prüfe dafür noch die QCD-Schätzung. Dabei trenne ich die Ereignisauswahl, die Hintergrundmodelle und die zusätzlichen Systematikvorlagen.
>
> <details><summary>Explored 10 files, 2 searches, a list</summary>
>
> - Read `./shapes/estimations/qcd.py`
> - Read `./plotting/plot_shapes_control_es_shifts.py`
> - Read `./config/shapes/process_selection.py`
> - Read `./run_control.sh`
> - Read `./tau_id_es_measurement/emb_tau_id_sfs_ul.sh`
> - Read `./shapes/do_estimations.py`
> - Read `./plotting/plot_shapes_control_es_shifts.py`
> - Read `./config/shapes/tauid_measurement_binning.py`
> - Read `./config/shapes/variations.py`
> - Searched for `binwidth|bin_width|bin.width|normalizeby|norm.*width|density` in `plot_shapes_control_es_shifts.py`
> - Read `./plotting/plot_shapes_control_es_shifts.py`
> - Listed files in `plotting`
> - Searched for `normalizeByBinWidth|normalize_by_bin_width` in `Dumbledraw`
>
> </details>
</details>

**CONTROL erstellt einen Daten-Modell-Vergleich für eure ausgewählten μτ-Ereignisse.** Damit prüft ihr, ob Ereignisanzahl und Verteilungsform durch Embedding und die Hintergrundmodelle beschrieben werden — als Vorbereitung auf die TauID-/TauES-Messung.

**1. Es wählt eine Probe mit vielen Tau-Paar-Ereignissen aus.**

Das gesuchte Signal ist ungefähr:

\[
Z/\gamma^* \rightarrow \tau^+\tau^-
\rightarrow \mu+\tau_h+\text{Neutrinos}.
\]

Ein Tau zerfällt zu einem Myon, der andere hadronisch. Der rekonstruierte hadronische Zerfall heißt \(\tau_h\).

Eure Auswahl soll dieses Signal anreichern und Hintergründe reduzieren:

| Bedingung | Physikalischer Zweck |
|---|---|
| Myon und Tau haben entgegengesetzte Ladungen | Passt zum Tau-Paar-Signal |
| Myon-\(p_T>26\) GeV und Tau-\(p_T>20\) GeV | Ausreichend gut messbare Kandidaten |
| Single-Muon-Trigger | Das Ereignis erfüllt die vorgesehene Triggerauswahl |
| Myon-Isolation `<0.15` | Unterdrückt unter anderem Myonen innerhalb von Jets |
| `mt_1<65` GeV | Unterdrückt insbesondere W+Jets |
| Tau-ID: Tight gegen Jets, VVLoose gegen Elektronen, Tight gegen Myonen | Reduziert falsch identifizierte Tau-Kandidaten |
| Leptonvetos und erlaubte Zerfallsmodi | Schränkt die Ereignistopologie weiter ein |

Diese Grundauswahl gilt für Daten, MC und Embedding. Die Definition steht in [channel_selection.py](./smhtt_ul/config/shapes/channel_selection.py:280).

**2. Es stellt die erwarteten Beiträge zusammen.**

| Beitrag | Rolle |
|---|---|
| **Daten** | Tatsächlich beobachtete 2024C-Ereignisse |
| **Embedding** | Datenbasierte Beschreibung des Taupaaranteils |
| **MC** | Beschreibung weiterer Beiträge, beispielsweise W+Jets, Top, Dibosonen und fehlidentifizierter Kandidaten |
| **QCD-Schätzung** | Aus einer Kontrollregion in Daten bestimmter Multijet-Hintergrund |

MC-Ereignisse werden auf eure **7,25 fb⁻¹** normiert und erhalten zusätzlich ihre Effizienz- und Korrekturgewichte.

Embedding erhält seine Selektions- und Myon-Korrekturgewichte. Es bekommt keinen zusätzlichen MC-Luminositätsfaktor. Der zusätzliche nominale Embedding-TauID-SF ist bei deinem aktuellen Aufruf ausgeschaltet.

Der Code schreibt auch alternative MC-Taupaarvorlagen. Im aktuellen Embedding-Kontrollplot wird **EMB als Taupaarbeschreibung** verwendet; beispielsweise wird MC-`ZTT` dort nicht zusätzlich auf EMB gestapelt.

**3. Es erzeugt die sichtbare μτ-Massenverteilung.**

Die dargestellte Größe ist:

\[
m_\mathrm{vis}=\sqrt{(p_\mu+p_{\tau_h})^2}.
\]

Sie verwendet die sichtbaren rekonstruierten Zerfallsprodukte. Die Neutrinos fehlen darin. Deshalb entspricht diese Verteilung nicht einfach einer schmalen Verteilung bei der vollständigen Z-Masse.

In jedem Bin werden die Ereignisgewichte addiert:

\[
N_i=\sum_{\text{Ereignisse im Bin }i}w.
\]

Die Auswertung erfolgt getrennt nach Tau-Zerfallsmodus und Tau-\(p_T\). So könnt ihr erkennen, ob eine Abweichung nur bestimmte Tau-Arten oder Impulsbereiche betrifft.

Aktuell erzeugt Python **14 Kategorien**, während die Shell **neun davon zeichnet**. Die Bin-Grenzen kommen aus eurem Binning; zusätzliche Kategorien ohne eigenen YAML-Eintrag verwenden das Standard-Binning.

**4. Es schätzt QCD aus Ereignissen mit gleichen Ladungen.**

Für die **SS-Kontrollregion** verlangt der Code gleiche statt entgegengesetzter Ladungen. Dort ist das gesuchte Taupaar-Signal unterdrückt.

Aus den SS-Daten werden die vorhergesagten Nicht-QCD-Beiträge abgezogen. Der Rest dient als QCD-Vorlage:

\[
H_{\mathrm{QCD,OS}}
=
R_{\mathrm{OS/SS}}
\left(
H_{\mathrm{Daten,SS}}
-
H_{\mathrm{NichtQCD,SS}}
\right).
\]

**Für deinen aktuellen 2024-μτ-Lauf steht dieser Übertragungsfaktor auf \(R_{\mathrm{OS/SS}}=1.0\).** Das ist eine eingestellte Annahme; der CONTROL-Schritt misst diesen Faktor nicht selbst. [Implementierung](./smhtt_ul/shapes/do_estimations.py:313)

Es werden Varianten mit Embedding-basierter und MC-basierter Hintergrundsubtraktion erzeugt. Dein Embedding-Plot verwendet die dazu passende QCD-Schätzung.

Die AntiIso-Histogramme werden ebenfalls vorbereitet, aber **in diesem aktuellen μτ-QCD-Aufruf nicht ausgewertet**.

**5. Es erzeugt zusätzliche Systematikvorlagen.**

Mit deinen Änderungen entstehen zusätzlich:

- die **156 vorhandenen nativen MC-Variationen** je MC-Datensatz;
- die **10 regulären Embedding-Variationen**;
- Top-\(p_T\)- und Jet→Tau-Fake-Variationen aus Gewichtsformeln.

Diese zeigen, wie sich Form oder Anzahl bei veränderten Kalibrierungen und Gewichten ändern. Variierte Größen werden auch in den Schnitten verwendet: Ein Ereignis kann dadurch beispielsweise eine Auswahlgrenze überschreiten.

Dein separater Embedding-ES-Scan bleibt bei `ES_UP=ES_DOWN=0.0` beim nominalen Energiepunkt. Außerdem wird QCD nicht automatisch für jede neue Systematik erneut bestimmt.

**6. Es zeichnet die nominalen Kontrollplots.**

Die Plots zeigen die Datenpunkte, die gestapelten Modellbeiträge und deren Verhältnis. Wegen der unterschiedlichen Bin-Breiten wird die Höhe durch die Bin-Breite geteilt, also ungefähr \(dN/dm_\mathrm{vis}\) dargestellt.

Das gezeichnete Fehlerband ist aktuell **statistisch**. Die zusätzlichen Systematikvorlagen werden gespeichert, aber nicht automatisch zu diesem Band zusammengefügt.

CONTROL liefert damit die Histogramme und Vergleichsplots, anhand derer ihr Normierung, Form und Hintergrundbeschreibung beurteilt. **Neue TauID-SFs oder eine Tau-Energieskala werden in diesem Schritt noch nicht angepasst oder gemessen.**

> INFO     ntuple_processor.booking Writing validation info for 2024 - mt - data to validation_database/Second_try_Run3_2024C_allSyst/2024_mt_data.yaml     booking.py:639
>                       INFO     ntuple_processor.booking Running ntuple validation for 2024 - mt - EMB                                                                           booking.py:528
> [2026-10-27 12:31:43] INFO     ntuple_processor.booking Validation for 2024 - mt - EMB passed                                                                                   booking.py:631
>                       INFO     ntuple_processor.booking Writing validation info for 2024 - mt - EMB to validation_database/Second_try_Run3_2024C_allSyst/2024_mt_EMB.yaml       booking.py:639
> [2026-10-27 12:31:46] INFO     ntuple_processor.booking Running ntuple validation for 2024 - mt - DY                                                                            booking.py:528
> Error in <TNetXNGFile::Open>: [ERROR] Server responded with an error: [3012] Internal timeout
>
> Traceback (most recent call last):
>   File "/work/skaiser/Embedding/SMHTT_UL/smhtt_ul/shapes/produce_shapes_tauid_es.py", line 1008, in <module>
>     main(args)
>   File "/work/skaiser/Embedding/SMHTT_UL/smhtt_ul/shapes/produce_shapes_tauid_es.py", line 505, in main
>     nominals[args.era]["datasets"][channel] = shape_utils.get_nominal_datasets(
>                                               ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
>   File "/work/skaiser/Embedding/SMHTT_UL/smhtt_ul/shapes/utils.py", line 136, in get_nominal_datasets
>     datasets[key] = dataset_from_crownoutput(
>                     ^^^^^^^^^^^^^^^^^^^^^^^^^
>   File "/work/skaiser/Embedding/SMHTT_UL/smhtt_ul/ntuple_processor/booking.py", line 558, in dataset_from_crownoutput
>     populate_val_database(root_file, validation_dict, friend_paths)
>   File "/work/skaiser/Embedding/SMHTT_UL/smhtt_ul/ntuple_processor/booking.py", line 441, in populate_val_database
>     root_file = TFile.Open(root_file_path)
>                 ^^^^^^^^^^^^^^^^^^^^^^^^^^
>   File "/cvmfs/sft.cern.ch/lcg/views/LCG_108/x86_64-el9-gcc15-opt/lib/ROOT/_pythonization/_tfile.py", line 95, in _TFileOpen
>     raise OSError('Failed to open file {}'.format(str(args[0])))
> OSError: Failed to open file root://cmsdcache-kit-disk.gridka.de:1094//store/user/skaiser/CROWN/ntuples/tauid_2024C_mt_all_revised_v2/CROWNRun/2024/DYto2Mu-2Jets_Bin-2J-MLL-50_TuneCP5_13p6TeV_amcatnloFXFX-pythia8_RunIII2024Summer24NanoAODv15-150X_mcRun3_2024_realistic_v2-v3/mt/DYto2Mu-2Jets_Bin-2J-MLL-50_TuneCP5_13p6TeV_amcatnloFXFX-pythia8_RunIII2024Summer24NanoAODv15-150X_mcRun3_2024_realistic_v2-v3_22.root
> /cvmfs/sft.cern.ch/lcg/views/LCG_108/x86_64-el9-gcc15-opt/lib/DistRDF/__init__.py:231: FutureWarning:
> In ROOT 6.36, the ROOT.RDF.Experimental.Distributed module has become just ROOT.RDF.Distributed. ROOT 6.38
> will remove the 'Experimental' keyword completely, so it is suggested to move to the stable API in user
> code. You can now change lines such as:
> ```
> connection = ... # your distributed Dask client or SparkContext
> RDataFrame = ROOT.RDF.Experimental.Distributed.[Backend].RDataFrame
> df = RDataFrame(..., [daskclient,sparkcontext] = connection)
> ```
> to simply:
> ```
> connection = ... # your distributed Dask client or SparkContext
> df = ROOT.RDataFrame(..., executor = connection)
> ```
>
>   warnings.warn(msg_warng, FutureWarning)
> bash-5.1$

<details><summary>3 previous messages</summary>

> Der Lauf bricht beim Öffnen einer DY-Datei auf dCache ab, noch vor der Systematikbuchung. Ich prüfe, wie die Validierung damit umgeht und was beim Neustart wiederverwendet wird.
>
> <details><summary>Explored 4 files, ran a command, searched the web</summary>
>
> Searched the web for `site.root.cern.ch TFile Open XRootD timeout retry OSError ...`
>
> <details><summary>Explored 4 files</summary>
>
> - Read `./ntuple_processor/booking.py`
> - Read `./ntuple_processor/run.py`
> - Read `./run_control.sh`
> - Read `./tau_id_es_measurement/emb_tau_id_sfs_ul.sh`
>
> </details>
>
> - Ran `python3 -u - <<'PY'
> from pathlib import Path
> root=Path('validation_database')
> for tag in ['Second_try_Run3_2024C','Second_try_Run3_2024C_allSyst']:
>  p=root/tag
>  print(tag)
>  if p.is_dir():
>   for item in sorted(p.glob('2024_mt_*.yaml')):
>    print(item.name, item.stat().st_size)
>  else: print('nicht vorhanden')
> nick='DYto2Mu-2Jets_Bin-2J-MLL-50_TuneCP5_13p6TeV_amcatnloFXFX-pythia8_RunIII2024Summer24NanoAODv15-150X_mcRun3_2024_realistic_v2-v3'
> needle=f'{nick}_22.root'
> for tag in ['Second_try_Run3_2024C','Second_try_Run3_2024C_allSyst']:
>  p=root/tag/'2024_mt_DY.yaml'
>  if p.exists():
>   text=p.read_text()
>   print(tag,'fragliche Datei im Cache=',needle in text)
> PY`
>
> </details>
>
> <details><summary>Ran a command</summary>
>
> - Ran `python3 -u - <<'PY'
> from pathlib import Path
> import yaml
> base=Path('validation_database')
> for sample in ['data','EMB']:
>  old=base/'Second_try_Run3_2024C'/f'2024_mt_{sample}.yaml'
>  new=base/'Second_try_Run3_2024C_allSyst'/f'2024_mt_{sample}.yaml'
>  print(sample,'neue und alte Validierung identisch:', old.read_bytes()==new.read_bytes())
> p=base/'Second_try_Run3_2024C'/'2024_mt_DY.yaml'
> d=yaml.safe_load(p.read_text())
> entries=d['files']
> print('Alte DY-Validierung:',len(entries),'Dateien; alle v2:',all('/tauid_2024C_mt_all_revised_v2/' in path for path in entries))
> print('Dateien mit Branch-Unterschieden:',sum(bool(v.get('difference')) or bool(v.get('friends_difference')) for v in entries.values()))
> for path,info in entries.items():
>  if '/DYto2Mu-2Jets_Bin-2J-MLL-50_' in path and path.endswith('_22.root'):
>   print('Betroffene Datei: is_empty=',info['is_empty'],'friend_is_empty=',info['friend_is_empty'])
> PY`
>
> </details>
</details>

**Der Abbruch kommt von einem dCache-/XRootD-Timeout beim Öffnen einer DY-Datei.** Er passiert noch während der Validierung, vor der Systematikbuchung. Die `FutureWarning` ganz unten ist nicht die Ursache.

Ich habe nachgesehen: Die vorherige Validierung unter `Second_try_Run3_2024C` enthält bereits dieselbe **v2-Produktion mit allen Variationsnamen**. Auch die betroffene Datei war dort als nicht leer erfasst.

**Wenn du die v2-Ntuples und Friends seitdem nicht ersetzt hast, kannst du diese Validierung wiederverwenden:**

1. Ersetze im CONTROL-Aufruf in [emb_tau_id_sfs_ul.sh, Zeile 151](./smhtt_ul/tau_id_es_measurement/emb_tau_id_sfs_ul.sh:151):

   ```sh
   --validation-tag "${TAG}" --binning-tag "${BIN_TAG}" \
   ```

   durch:

   ```sh
   --validation-tag "Second_try_Run3_2024C" --binning-tag "${BIN_TAG}" \
   ```

2. Starte erneut:

   ```sh
   sh run_control.sh
   ```

Der Ausgabe-Tag bleibt `Second_try_Run3_2024C_allSyst`. **Alle Systematik-Histogramme werden weiterhin neu berechnet.** Der Validierungscache beschreibt die Eingabedateien und ihre Branches, nicht die Auswahl der erzeugten Histogramme.

Damit vermeidest du die erneute Metadatenvalidierung. Beim anschließenden Lesen der Ereignisse benötigt ROOT weiterhin eine funktionierende dCache-Verbindung.

> was macht das : def get_2024_mt_variations(quantities_per_vars):
>     """Alle vorhandenen Systematik-Shifts; EMB-ES-Scanpunkte laufen separat."""
>     result = []
>     histogram_names = set()
>
>     for native_name in sorted(quantities_per_vars):
>         if native_name.startswith("EMBtauESshift_"):
>             continue
>
>         histogram_name = native_name
>
>         if native_name.startswith("singleMuonTriggerSF"):
>             histogram_name = native_name.replace(
>                 "singleMuonTriggerSF", "CMS_eff_m_trigger_emb_2024", 1
>             )
>
>         # Nur das Histogrammetikett vereinheitlichen.
>         # Der zweite Name in ReplaceVariable bleibt der exakte Ntuple-Name.
>         for ending, replacement in (
>             ("UP", "Up"),
>             ("DOWN", "Down"),
>             ("Up_2024", "_2024Up"),
>             ("Down_2024", "_2024Down"),
>         ):
>             if histogram_name.endswith(ending):
>                 histogram_name = histogram_name[:-len(ending)] + replacement
>                 break
>
>         if histogram_name in histogram_names:
>             raise ValueError(f"Doppelter Systematikname: {histogram_name}")
>
>         histogram_names.add(histogram_name)
>         result.append(ReplaceVariable(histogram_name, native_name))
>
>     return result

**Die Funktion erstellt eine Liste von Anweisungen für zusätzliche Systematik-Histogramme.** Dabei bestimmt sie für jede Variation zwei Dinge: **Wie heißt sie im Ntuple, und wie soll das Histogramm heißen?**

Ich gehe sie der Reihe nach durch.

1. **`quantities_per_vars` enthält die vorhandenen Variationen**

   Vereinfacht sieht die übergebene Information so aus:

   ```python
   {
       "CMS_pileup_2024Up": ["puweight"],
       "CMS_eff_m_id_stat_2024Up": ["id_wgt_mu_1"],
   }
   ```

   Links steht der Shiftname, rechts stehen die davon betroffenen Größen.

2. **Zwei leere Sammlungen werden angelegt**

   ```python
   result = []
   histogram_names = set()
   ```

   - `result`: Hier werden die fertigen Variationsanweisungen gesammelt.
   - `histogram_names`: Merkt sich bereits verwendete Histogrammbezeichnungen, damit sie eindeutig bleiben.

3. **Die Funktion geht die vorhandenen Shiftnamen durch**

   ```python
   for native_name in sorted(quantities_per_vars):
   ```

   Beim Durchlaufen eines Dictionarys erhält Python dessen Schlüssel — hier also die Shiftnamen. `sorted()` ordnet sie alphabetisch.

   Beispielsweise ist `native_name` in einem Durchlauf:

   ```python
   "CMS_pileup_2024Up"
   ```

   Diese Schleife läuft über **Variationsnamen**, noch nicht über Ereignisse.

4. **Embedding-ES-Scanpunkte werden ausgespart**

   ```python
   if native_name.startswith("EMBtauESshift_"):
       continue
   ```

   `startswith()` prüft den Anfang des Namens. Ein Name wie

   ```text
   EMBtauESshift_0p1
   ```

   wird hier übersprungen. `continue` bedeutet: **Gehe direkt zum nächsten Shiftnamen.**

   Diese Energie-Scanpunkte behandelt euer Produzent separat über die ES-Grenzen.

5. **Die Histogrammbezeichnung wird festgelegt**

   Zunächst:

   ```python
   histogram_name = native_name
   ```

   Beide Namen sind damit erst einmal gleich. Danach werden bestimmte Schreibweisen vereinheitlicht:

   | Name im Ntuple | Bezeichnung des Histogramms |
   |---|---|
   | `singleMuonTriggerSFUp` | `CMS_eff_m_trigger_emb_2024Up` |
   | `CMS_eff_m_trigger_stat_2024UP` | `CMS_eff_m_trigger_stat_2024Up` |
   | `CMS_scale_met_unclustered_energyUp_2024` | `CMS_scale_met_unclustered_energy_2024Up` |

   Bei:

   ```python
   native_name.replace(
       "singleMuonTriggerSF", "CMS_eff_m_trigger_emb_2024", 1
   )
   ```

   bedeutet die `1`: Ersetze nur das erste Vorkommen.

   Für die anderen Schreibweisen prüft die innere Schleife die möglichen Endungen:

   ```python
   if histogram_name.endswith(ending):
       histogram_name = histogram_name[:-len(ending)] + replacement
       break
   ```

   Die Zeile entfernt die alte Endung und hängt die neue an. Beispielsweise:

   ```text
   alter Text:    ABCUP
   alte Endung:   UP
   ohne Endung:   ABC
   neue Endung:   Up
   Ergebnis:     ABCUp
   ```

   `break` beendet anschließend nur diese **innere Endungsschleife**.

   **`native_name` behält immer seine ursprüngliche Schreibweise.** Die Ntuple-Branches werden dadurch nicht umbenannt.

6. **Doppelte Ausgabebezeichnungen werden verhindert**

   ```python
   if histogram_name in histogram_names:
       raise ValueError(...)
   ```

   Falls zwei verschiedene Eingaben nach der Umbenennung dieselbe Histogrammbezeichnung bekommen, bricht die Funktion mit einer verständlichen Fehlermeldung ab.

7. **Die Variationsanweisung wird gespeichert**

   ```python
   histogram_names.add(histogram_name)
   result.append(ReplaceVariable(histogram_name, native_name))
   ```

   Das erste Argument von `ReplaceVariable` ist die **Histogrammbezeichnung**, das zweite der **exakte gesuchte Ntuple-Shiftname**.

   Beispielsweise:

   ```python
   ReplaceVariable(
       "CMS_eff_m_trigger_stat_2024Up",
       "CMS_eff_m_trigger_stat_2024UP",
   )
   ```

8. **Die fertige Liste wird zurückgegeben**

   ```python
   return result
   ```

   Der Histogrammproduzent verwendet diese Liste anschließend zum Buchen der zusätzlichen Vorlagen.

Bei euren aktuellen Eingaben liefert die Funktion **156 Anweisungen für einen MC-Datensatz** beziehungsweise **10 für Embedding**. Das tatsächliche Lesen der Ereignisse, Anwenden der veränderten Gewichte und Füllen der Histogramme passiert anschließend im `ntuple_processor`.

> warum embedding auslsassen, was ist das mit dem trigger und wo wird quantities_per_vars erzeugt und übergeben

<details><summary>2 previous messages</summary>

> Ich prüfe die drei Stellen zusammen: welche Embedding-Variationen gebucht werden, warum der Trigger zwei Namen hat und wie `quantities_per_vars` vom ROOT-Tree bis zur Funktion gelangt.
>
> <details><summary>Explored 7 files, 4 searches</summary>
>
> - Read `./tau_embedding_settings_SFs.py`
> - Searched for `singleMuonTriggerSF|singlemuon_trigger_variation|setup_embedding` in `tau_embedding_settings_SFs.py`
> - Searched for `singleMuonTriggerSF|CMS_eff_m_id_stat_2024Up|EMBtauESshift_0p1` in `2024_mt_EMB.yaml`
> - Searched for `ES_UP|ES_DOWN` in `run_control.sh`
> - Read `./config/shapes/variations.py`
> - Read `./shapes/produce_shapes_tauid_es.py`
> - Read `./ntuple_processor/booking.py`
> - Searched for `^class Dataset` in `_booking.py`
> - Read `./validation_database/Second_try_Run3_2024C_allSyst/2024_mt_EMB.yaml`
> - Read `./ntuple_processor/utils/_booking.py`
> - Read `./shapes/produce_shapes_tauid_es.py`
>
> </details>
</details>

**Embedding wird nicht insgesamt ausgelassen. Übersprungen werden hier nur seine Energie-Scanpunkte.** Die drei Dinge hängen so zusammen:

1. **Welche Embedding-Variationen werden verwendet?**

   Der Produzent läuft ausdrücklich über MC **und Embedding**:

   ```python
   for process in sorted(simulatedProcsDS[channel] | embS):
   ```

   Das steht in [produce_shapes_tauid_es.py, Zeile 733](./smhtt_ul/shapes/produce_shapes_tauid_es.py:733).

   Für Embedding werden dabei die **10 regulären Variationen** gebucht: Myon-ID, Myon-Isolation und Myontrigger.

   Nur diese Namen werden übersprungen:

   ```text
   EMBtauESshift_0p1
   EMBtauESshift_minus0p1
   …
   ```

   Das sind vorbereitete **Energie-Scanpunkte**, beispielsweise für eine gezielte Verschiebung der Tau-Energie. Sie werden über einen separaten Codepfad als Vorlagen wie `emb0p1` erzeugt. Dafür verwendet der Produzent `ES_UP`, `ES_DOWN` und `TES_PRECISION`.

   **Bei deinen Grenzen `0.0/0.0` entstehen aktuell keine zusätzlichen Embedding-Energiepunkte.**

2. **Was passiert mit dem Triggernamen?**

   Eure Embedding-Ntuples verwenden für diese Quelle noch den Namen:

   ```text
   singleMuonTriggerSFUp
   ```

   Er stammt aus der separaten CROWN-Datei [tau_embedding_settings_SFs.py](~/mnt/work/Embedding/Kingmaker_tauID/KingMaker/CROWN/analysis_configurations/tau/tau_embedding_settings_SFs.py:390).

   Dabei geht es um das **Triggergewicht**, nicht um die Ja/Nein-Triggerauswahl:

   | Größe | Bedeutung |
   |---|---|
   | `trg_single_mu24` | Besteht die Triggerauswahl? |
   | `trg_wgt_single_mu24` | Nominales Trigger-Korrekturgewicht |
   | `trg_wgt_single_mu24__singleMuonTriggerSFUp` | Nach oben variierte Triggergewicht-Version |

   Unsere Funktion erstellt dafür:

   ```python
   ReplaceVariable(
       "CMS_eff_m_trigger_emb_2024Up",  # Histogrammbezeichnung
       "singleMuonTriggerSFUp",        # Exakter Ntuple-Shiftname
   )
   ```

   **Physikalisch bleibt es dieselbe vorhandene Variation.** Wir vereinheitlichen lediglich ihre Bezeichnung im Ausgabehistogramm.

3. **Woher kommt `quantities_per_vars`?**

   Es wird bei der Ntuple-Validierung in [booking.py, Zeile 360](./smhtt_ul/ntuple_processor/booking.py:360) aus der Branchliste des ROOT-Trees aufgebaut.

   Beispielsweise wird dieser Branch:

   ```text
   puweight__CMS_pileup_2024Up
   ```

   an `__` zerlegt. Daraus entsteht die Zuordnung:

   ```python
   {
       "CMS_pileup_2024Up": ["puweight"]
   }
   ```

   Wenn mehrere Größen denselben Shift besitzen, werden sie gemeinsam aufgelistet:

   ```python
   {
       "eine_TauES_Variation": ["pt_2", "m_vis", "mt_1", ...]
   }
   ```

   Diese Informationen werden im Validierungs-YAML gespeichert. Bei vorhandener Validierung werden sie daraus geladen und anschließend am `Dataset` hinterlegt.

   **Übergeben wird das Dictionary hier:** [produce_shapes_tauid_es.py, Zeile 741](./smhtt_ul/shapes/produce_shapes_tauid_es.py:741):

   ```python
   syst = variations.get_2024_mt_variations(
       units[0].dataset.quantities_per_vars
   )
   ```

   `units[0]` ist die erste Analyseeinheit des Prozesses. Alle seine Kategorien verwenden dasselbe Dataset; deshalb reicht diese erste Einheit, um die gemeinsamen Variationsinformationen abzurufen.

> warum das überspringen : Nur diese Namen werden übersprungen:
> ```
> EMBtauESshift_0p1
> EMBtauESshift_minus0p1
> …
> ```
>
> Das sind vorbereitete **Energie-Scanpunkte**, beispielsweise für eine gezielte Verschiebung der Tau-Energie. Sie werden über einen separaten Codepfad als Vorlagen wie `emb0p1` erzeugt. Dafür verwendet der Produzent `ES_UP`, `ES_DOWN` und `TES_PRECISION`.
>
> **Bei deinen Grenzen `0.0/0.0` entstehen aktuell keine zusätzlichen Embedding-Energiepunkte. acht das run2 auch ?**

<details><summary>4 previous messages</summary>

> Context compaction
>
> Source: automatic
> Status: completed
>
> Ich prüfe, ob der bisherige Run-2-Ablauf die Embedding-Energiepunkte ebenfalls separat erzeugt und was die Grenzen `0.0/0.0` dabei bewirken.
>
> <details><summary>Explored a list, ran a command</summary>
>
> - Ran `pwd`
>
> <details><summary>Explored a list</summary>
>
> - Listed files
>
> </details>
>
> </details>
>
> <details><summary>Explored 3 files, 2 searches, ran a command</summary>
>
> <details><summary>Explored 3 files, 2 searches</summary>
>
> - Read `./shapes/produce_shapes_tauid_es.py`
> - Read `./config/shapes/variations.py`
> - Read `./run_control.sh`
> - Searched for `EMBtauESshift|processname|tauESvariations` in `utils.py`
> - Searched for `ES_UP|ES_DOWN|TES_PRECISION|es-up|es-down|tes_precision` in `emb_tau_id_sfs_ul.sh`
>
> </details>
>
> - Ran `nl -ba shapes/produce_shapes_tauid_es.py | sed -n '665,705p'
> nl -ba shapes/utils.py | sed -n '180,226p'
> git -c safe.directory=/home/sebastian/mnt/work/Embedding/SMHTT_UL/smhtt_ul branch --list`
>
> </details>
</details>

**Ja, Run 2 behandelt diese Energiepunkte ebenfalls separat.** Ich habe das im lokalen Branch `tauID_SFs_dev` geprüft.

Warum? Die vielen `EMBtauESshift_*` beschreiben **verschiedene Werte derselben Tau-Energieskala**. Beispielsweise erhältst du ein Histogramm für nominale Energie, eines für eine Verschiebung um +0,1 %, eines für −0,1 % usw. Damit kann man später untersuchen, welche Energieskala die Daten am besten beschreibt. Das sind keine voneinander unabhängigen Unsicherheiten.

Die bisherige Umsetzung trennt deshalb:

- **Reguläre Systematiken:** zusätzliche Histogramme für einzelne Unsicherheitsvariationen.
- **Embedding-Energiescan:** eigene Vorlagen wie `emb0p1` und `embminus0p1`, erzeugt durch [`add_tauES_datasets()`](./smhtt_ul/shapes/utils.py:184).

**Run 2 benötigte keinen ausdrücklichen Filter**, weil dort nur fest aufgelistete Systematiken gebucht wurden. Unsere neue Funktion durchsucht dagegen alle vorhandenen Namen. Der Filter verhindert, dass sie dabei zusätzlich die kompletten Scanpunkte als gewöhnliche Systematiken einsammelt. Er erhält also die bisherige Trennung.

Mit deinen aktuellen Einstellungen

```bash
ES_UP="0.0"
ES_DOWN="0.0"
```

entsteht im [Scan-Code](./smhtt_ul/shapes/produce_shapes_tauid_es.py:566) keine zusätzliche Energievorlage. **Nominales Embedding und seine regulären Systematikvariationen bleiben enthalten.**

Wenn du auch Embedding-Energievorlagen erzeugen möchtest, setzt du beispielsweise:

```bash
ES_UP="1.0"
ES_DOWN="-1.0"
TES_PRECISION="0.1"
```

Dann wird der Bereich von −1 % bis +1 % in Schritten von 0,1 Prozentpunkten erzeugt. **Dafür ändern wir die Scan-Grenzen; der Filter bleibt bestehen.**

> bitte erkläre es einfacher un dphysikalischer wie das in run2 in Jans branch gemacht wird und ob er es auch auf 0.0 stehen hatt

<details><summary>3 previous messages</summary>

> Ich schaue in Jans Run-2-Branch nach, welche Energiegrenzen seine Aufrufe verwenden. Dann erkläre ich dir den physikalischen Unterschied an einem einfachen Beispiel.
>
> <details><summary>Ran a command</summary>
>
> - Ran `git -c safe.directory=/home/sebastian/mnt/work/Embedding/SMHTT_UL/smhtt_ul branch -a
> rg --files -g AGENTS.md -g '*run_control*' -g '*make_sfs*' -g '*tau_id_sfs*'`
>
> </details>
>
> System error
>
> Selected model is at capacity. Please try a different model.
</details>

<details><summary>2 previous messages</summary>

> <details><summary>Ran 2 commands</summary>
>
> - Ran `git -c safe.directory=/home/sebastian/mnt/work/Embedding/SMHTT_UL/smhtt_ul show origin/tauID_SFs_dev:make_sfs_18.sh`
> - Ran `git -c safe.directory=/home/sebastian/mnt/work/Embedding/SMHTT_UL/smhtt_ul show origin/tauID_SFs_dev:tau_id_es_measurement/emb_tau_id_sfs_ul.sh`
>
> </details>
>
> System error
>
> Selected model is at capacity. Please try a different model.
</details>

<details><summary>1 previous message</summary>

> <details><summary>Ran 2 commands</summary>
>
> - Ran `git -c safe.directory=/home/sebastian/mnt/work/Embedding/SMHTT_UL/smhtt_ul show origin/tauID_SFs_dev:make_sfs_all_root.sh | nl -ba | sed -n '1,110p'
> git -c safe.directory=/home/sebastian/mnt/work/Embedding/SMHTT_UL/smhtt_ul show origin/tauID_SFs_dev:make_sfs_18.sh | nl -ba | sed -n '1,28p'
> nl -ba run_control.sh | sed -n '13,23p'`
> - Ran `git -c safe.directory=/home/sebastian/mnt/work/Embedding/SMHTT_UL/smhtt_ul show origin/tauID_SFs_dev:shapes/produce_shapes_tauid_es.py | nl -ba | sed -n '85,130p'
> git -c safe.directory=/home/sebastian/mnt/work/Embedding/SMHTT_UL/smhtt_ul show origin/tauID_SFs_dev:tau_id_es_measurement/emb_tau_id_sfs_ul.sh | nl -ba | sed -n '153,185p'
> git -c safe.directory=/home/sebastian/mnt/work/Embedding/SMHTT_UL/smhtt_ul show origin/tauID_SFs_dev:submit/submit_shape_production_tauid_es.sh | nl -ba | sed -n '1,150p'`
>
> </details>
</details>

**In Jans gespeichertem Run-2-Startskript stehen tatsächlich `+20.0` und `−20.0`, nicht `0.0/0.0`.** Beim CONTROL-Schritt gibt es aber einen entscheidenden Unterschied.

Physikalisch geht es um diese Frage: **Wird die sichtbare Energie der eingebetteten Taus richtig rekonstruiert?**

Stell dir ein Tau mit einer rekonstruierten Energie von 100 GeV vor. Man betrachtet dasselbe Ereignis unter verschiedenen Annahmen:

- nominal: 100 GeV;
- Energie um 1 % erhöht: 101 GeV;
- Energie um 1 % verringert: 99 GeV.

Für jede Annahme wird ein eigenes Histogramm erzeugt. Dabei verändert sich beispielsweise die sichtbare Masse `m_vis` von Myon und Tau. Durch den Vergleich mit den Daten kann man später bestimmen, welche Tau-Energieskala passt.

**So ist Jans eigentliche TauID/ES-Produktion aufgebaut:** Diese Energieannahmen werden separat als Histogrammvorlagen wie `emb1p0` und `embminus1p0` erzeugt. Deshalb sammeln wir sie nicht zusätzlich über die allgemeine Systematikliste ein.

In seinem gespeicherten `make_sfs_18.sh` stehen:

```bash
20.0 \     # obere Energieverschiebung: +20 %
-20.0 \    # untere Energieverschiebung: −20 %
```

**Sein gespeicherter CONTROL-Aufruf aktiviert diesen Energiescan jedoch nicht:** Dort ist `--special-analysis "TauID_ES"` auskommentiert. Die eingetragenen Grenzen allein starten den Scan also nicht.

Bei dir ist `TauID_ES` aktiviert. Dafür verhindern deine Grenzen in [run_control.sh](./smhtt_ul/run_control.sh:17)

```bash
ES_UP="0.0"
ES_DOWN="0.0"
```

zusätzliche Energiepunkte. Du erzeugst damit das Embedding bei seiner nominalen Energieskala sowie die eingeschalteten regulären Systematikvariationen.

**Jans gespeicherter CONTROL-Schritt und deiner erzeugen somit beide keine zusätzlichen Energie-Scanpunkte – sie erreichen das über unterschiedliche Einstellungen.** Meine vorherige Aussage „genauso wie Run 2“ war dafür zu pauschal.

> das heißt, das auskommentieren und wieder 20 bis -20 nehmen ? Ist dann alles passend ? ich versehe immernoch nicht warum wir das in variations.py überspringen

<details><summary>3 previous messages</summary>

> Ich prüfe die beiden Schalter zusammen. Entscheidend ist, ob du Kontrollhistogramme oder zusätzlich Histogramme für verschiedene Tau-Energien erzeugen möchtest.
>
> <details><summary>Explored 4 files</summary>
>
> - Read `./tau_id_es_measurement/emb_tau_id_sfs_ul.sh`
> - Read `./run_control.sh`
> - Read `./config/shapes/variations.py`
> - Read `./shapes/produce_shapes_tauid_es.py`
>
> </details>
>
> System error
>
> You’ve hit your usage limit. Upgrade to Pro (https://chatgpt.com/explore/pro), visit https://chatgpt.com/settings/usage to purchase more credits or try again at 2:13 PM.
</details>

> das heißt, das auskommentieren und wieder 20 bis -20 nehmen ? Ist dann alles passend ? ich versehe immernoch nicht warum wir das in variations.py überspringen

**Bitte `--special-analysis TauID_ES` aktiviert lassen.** Wenn du zusätzlich die Energievorlagen für den Scan erzeugen möchtest, setzt du:

```bash
ES_UP="20.0"
ES_DOWN="-20.0"
TES_PRECISION="0.1"
```

**Den Filter in `variations.py` lässt du ebenfalls stehen.** Damit ist die Erzeugung der Energievorlagen eingeschaltet.

Die entscheidende Erklärung: **Es gibt im Programm zwei Wege, Histogramme zu erzeugen.**

1. `variations.py` kümmert sich um die normalen Systematikvariationen, beispielsweise eine Änderung des Triggergewichts.
2. Der separate Energie-Code erzeugt Histogramme für verschiedene Annahmen über die Tau-Energie. Genau diesen Weg verwendet auch Jans eigentlicher Messablauf.

Ein konkretes Beispiel:

```text
Ntuple-Zweige mit EMBtauESshift_1p0
                  ↓
       separater Energie-Code
                  ↓
      Histogrammvorlage emb1p0
```

Physikalisch bedeutet `emb1p0`: **Wie sähe unsere Verteilung aus, wenn wir die sichtbare Tau-Energie um 1 % erhöhen?**

Deshalb steht in `variations.py`:

```python
if native_name.startswith("EMBtauESshift_"):
    continue
```

Das bedeutet lediglich: **„Diese Energiepunkte bearbeitet der andere Teil des Programms.“** Die Zweige bleiben verfügbar und werden dort gelesen.

Würden wir den Filter entfernen, würden dieselben Energieannahmen zusätzlich über die allgemeine Systematikbuchung verarbeitet. Wir behalten die Trennung bei, damit die Vorlagen genauso organisiert werden wie im vorhandenen Messablauf.

Mit `0/0` hast du bisher ausdrücklich keine zusätzlichen Energiepunkte angefordert. Mit `20/−20` forderst du sie an. **Das Auskommentieren von `TauID_ES` würde diesen Scan wieder abschalten und außerdem deine neue 2024-Systematikbuchung umgehen.**

> wo muss ich was verändern ?

<details><summary>5 previous messages</summary>

> Ich prüfe kurz die aktuellen Zeilen in `run_control.sh` und im Hauptskript.
>
> <details><summary>Explored 3 files</summary>
>
> - Read `./run_control.sh`
> - Read `./tau_id_es_measurement/emb_tau_id_sfs_ul.sh`
> - Read `./config/shapes/variations.py`
>
> </details>
>
> Und wo bearbeitet Jan die TauEs Fälle in seinem Code wenn er es in nicht in variations.py macht ?
>
> Ich zeige dir die Stellen, an denen Jans Code die verschobenen Tau-Energien auswählt und daraus Histogramme erzeugt. Dazu nenne ich dir auch die genaue Änderung in deinem Starter.
>
> <details><summary>Explored 2 files, ran 2 commands</summary>
>
> <details><summary>Explored 2 files</summary>
>
> - Read `./shapes/produce_shapes_tauid_es.py`
> - Read `./shapes/utils.py`
>
> </details>
>
> - Ran `git -c safe.directory=/home/sebastian/mnt/work/Embedding/SMHTT_UL/smhtt_ul show origin/tauID_SFs_dev:shapes/produce_shapes_tauid_es.py | nl -ba | sed -n '425,460p'
> git -c safe.directory=/home/sebastian/mnt/work/Embedding/SMHTT_UL/smhtt_ul show origin/tauID_SFs_dev:shapes/utils.py | nl -ba | sed -n '169,242p'
> nl -ba shapes/utils.py | sed -n '257,350p'`
>
> - Ran `nl -ba shapes/utils.py | sed -n '348,359p'
> nl -ba ntuple_processor/booking.py | sed -n '765,811p'
> git -c safe.directory=/home/sebastian/mnt/work/Embedding/SMHTT_UL/smhtt_ul show origin/tauID_SFs_dev:shapes/produce_shapes_tauid_es.py | nl -ba | sed -n '566,588p'`
>
> </details>
</details>

**Jan verarbeitet die Embedding-Energiepunkte in `produce_shapes_tauid_es.py` und `shapes/utils.py`. Dieser Ablauf ist auch in deinem Code vorhanden.**

Die entsprechenden Stellen sind:

1. **Die gewünschten Energiepunkte festlegen:**
   In [produce_shapes_tauid_es.py:566](./smhtt_ul/shapes/produce_shapes_tauid_es.py:566) wird aus deinen Grenzen und der Schrittweite eine Liste erzeugt, beispielsweise:
   ```text
   +1.0 %, +0.9 %, …, −0.9 %, −1.0 %
   ```
   Anschließend wird `add_tauES_datasets()` aufgerufen.

2. **Für jeden Energiepunkt die passenden Ntuple-Spalten auswählen:**
   In [shapes/utils.py:184](./smhtt_ul/shapes/utils.py:184) erhält beispielsweise der Punkt **+1 %** den Namen `emb1p0`. Dafür verwendet der Code:
   ```text
   m_vis__EMBtauESshift_1p0
   ```
   anstelle von `m_vis`. Auch betroffene Auswahlschnitte verwenden die verschobenen Größen. Physikalisch wird damit geprüft: **Welche Ereignisse bestehen unsere Auswahl und welche Masse haben sie, wenn die Tau-Energie höher angenommen wird?**

3. **Diese Histogramme zur Berechnung anmelden:**
   Der Aufruf bei [produce_shapes_tauid_es.py:673](./smhtt_ul/shapes/produce_shapes_tauid_es.py:673) führt zu [`book_tauES_histograms()`](./smhtt_ul/shapes/utils.py:257). Dort werden die Energievorlagen sowie ihre SS- und Anti-Isolations-Kontrollhistogramme gebucht.

**Deshalb überspringt unsere allgemeine Funktion in `variations.py` diese Namen: Der oben beschriebene Code kümmert sich bereits darum, sobald du Energiepunkte anforderst.**

Zu deiner vorherigen Frage: Für den zusätzlichen Scan änderst du in [run_control.sh:17](./smhtt_ul/run_control.sh:17):

```bash
ES_UP="20.0"
ES_DOWN="-20.0"
TES_PRECISION="0.1"
```

`--special-analysis TauID_ES` im Hauptskript und den Filter in `variations.py` lässt du aktiviert.

> achso wir mussten das in variations.py extra ausschließen weil wir das hinzufügen der variations über eine schleife gelöst haben, Jan für run2 aber alle explizit reingeschrieben hat

**Ja, genau so ist es.**

Jan trägt für Run 2 die **gewünschten Systematiken ausdrücklich ein**. Die Embedding-Energiepunkte landen dadurch gar nicht in dieser Liste.

Unsere neue Schleife sammelt dagegen **alle vorhandenen Variationsnamen aus den Ntuples** ein — einschließlich `EMBtauESshift_*`.

Deshalb schließen wir diese Namen ausdrücklich aus: **Die Energiepunkte werden bereits über Jans separaten ES-Code verarbeitet.** So behalten wir die bisherige Organisation der Histogramme bei.

> Und wir haben fast alle aus Run2 ? Prüfe das

<details><summary>3 previous messages</summary>

> Ich vergleiche die in Jans Run-2-Ablauf gebuchten Systematiken mit euren vorhandenen 2024-Variationen. Dabei prüfe ich auch, für welche Prozesse sie verwendet werden — die Namen allein reichen für den Vergleich nicht aus.
>
> <details><summary>Explored 6 files, 2 searches, a list, ran 3 commands</summary>
>
> <details><summary>Explored 2 files, a list</summary>
>
> - Listed files in `Second_try_Run3_2024C`
> - Read `./shapes/produce_shapes_tauid_es.py`
> - Read `./run_control.sh`
>
> </details>
>
> - Ran `git -c safe.directory=/home/sebastian/mnt/work/Embedding/SMHTT_UL/smhtt_ul show origin/tauID_SFs_dev:shapes/produce_shapes_tauid_es.py | nl -ba | sed -n '710,966p'`
>
> <details><summary>Explored 2 files, a search</summary>
>
> - Read `./config/shapes/variations.py`
> - Read `./shapes/estimations/ttbar_emb.py`
> - Searched for `do_emb_tt|do-emb-tt|emb_tt|ttbar_emb` in `do_estimations.py`
>
> </details>
>
> - Ran `git -c safe.directory=/home/sebastian/mnt/work/Embedding/SMHTT_UL/smhtt_ul show origin/tauID_SFs_dev:config/shapes/variations.py | rg -n '^([[:alnum:]_]+) ?=|ReplaceVariable\('`
>
> <details><summary>Explored 3 files, a search</summary>
>
> - Read `./validation_database/Second_try_Run3_2024C_allSyst/2024_mt_DY.yaml`
> - Searched for `^quantities_per_vars:|^  CMS_|^  singleMuonTriggerSF|^  EMBtauESshift` in `2024_mt_EMB.yaml`
> - Read `./config/shapes/variations.py`
> - Read `./shapes/do_estimations.py`
>
> </details>
>
> - Ran `git -c safe.directory=/home/sebastian/mnt/work/Embedding/SMHTT_UL/smhtt_ul show origin/tauID_SFs_dev:config/shapes/variations.py | nl -ba | sed -n '661,772p'
> nl -ba config/shapes/process_selection.py | sed -n '116,141p'`
>
> </details>
>
> <details><summary>Ran a command</summary>
>
> - Ran `rg --files -g AGENTS.md -g '*2024_mt_*.yaml' -g '*variations.py' -g '*produce_shapes_tauid_es.py'
> git -c safe.directory=/home/sebastian/mnt/work/Embedding/SMHTT_UL/smhtt_ul status --short`
>
> </details>
</details>

**Ja: Für Jans `mt`-Messablauf mit `TauID_ES` haben wir die wesentlichen Systematikgruppen auch für 2024.** Ich habe seine tatsächlich gebuchten Variationen mit eurem aktuellen Code und den Validierungsdateien verglichen.

| Physikalischer Effekt aus Run 2 | Bei euch für 2024 |
|---|---|
| Pileup | Vorhanden |
| Jet-Energieskala, JES | Vorhanden, aber andere Aufteilung der Quellen |
| MET und Recoil | Vorhanden |
| Tau-Energieskala im MC | Vorhanden, nach Zerfallsmodus **und \(p_T\)** aufgeteilt |
| Tau-ID-Skalierungsfaktoren im MC | Vorhanden, ebenfalls feiner aufgeteilt |
| Myon→Tau-Verwechslung: Energie und ID | Vorhanden |
| Myon-Trigger | Vorhanden, statistischer und systematischer Anteil getrennt |
| Top-\(p_T\)-Gewichtung | Dieselben zusätzlichen Gewichtsvariationen |
| Jet→Tau-Verwechslung | Dieselben zusätzlichen Gewichtsvariationen |
| Embedding-Energiescan | Separater Ablauf wie bei Jan; bei dir jetzt `+20/−20` aktiviert |

Die neue Buchung steht in [produce_shapes_tauid_es.py:728](./smhtt_ul/shapes/produce_shapes_tauid_es.py:728).

**Drei Unterschiede solltest du kennen:**

- **JES ist keine identische Liste:** Jan bucht 28 Quellen einschließlich Gesamtvariation; eure Ntuples enthalten 12 einschließlich Gesamtvariation. Wir verwenden alle vorhandenen 2024-Quellen, reproduzieren aber nicht jede alte Quelle einzeln.
- **Die HEM-Variation aus 2018 fehlt für 2024.** Sie gehört zum damaligen Detektorproblem und muss nicht übernommen werden.
- **Die zusätzliche Unsicherheit auf Top-Verunreinigung im Embedding ist bei deinem CONTROL ausgeschaltet:** `#--do-emb-tt` in [Zeile 162](./smhtt_ul/tau_id_es_measurement/emb_tau_id_sfs_ul.sh:162). Jan hatte sie eingeschaltet. Diese entsteht nachträglich bei der Hintergrundschätzung.

Zusätzlich erzeugt ihr unter anderem Myon-ID-, Myon-Isolations- und Jet-Auflösungsvariationen, die Jan in diesem Run-2-Pfad nicht ausdrücklich gebucht hat.

**Ihr deckt damit die wesentlichen Run-2-Effekte ab und erzeugt zusätzliche 2024-Vorlagen. Eine exakt identische Systematikliste ist es wegen der anderen Aufteilung und der ausgeschalteten Embedding-Top-Unsicherheit nicht.**

> was meint das : **JES ist keine identische Liste:** Jan bucht 28 Quellen einschließlich Gesamtvariation; eure Ntuples enthalten 12 einschließlich Gesamtvariation. Wir verwenden alle vorhandenen 2024-Quellen, reproduzieren aber nicht jede alte Quelle einzeln

<details><summary>2 previous messages</summary>

> Ich schaue kurz in die CROWN-Konfiguration, ob die 2024-Quellen dort als zusammengefasste JES-Quellen definiert sind.
>
> <details><summary>Explored 2 files, 3 searches</summary>
>
> - Searched for `regroup|Regroup|Absolute|RelativeSample|CMS_scale_j_Total|jes_sources|jes_uncertainty` in `variations.py`
> - Read `./config/shapes/variations.py`
> - Searched for `CMS_scale_j_.*:` in `2024_mt_DY.yaml`
> - Read `./analysis_configurations/tau/variations.py`
> - Searched for `full_jes|jes.*split|JES.*split|jes.*[Ss]ources|[Ff]ull.*JES|[Rr]egroup` in `config_run3_v15_tau_embedding_tauid_es_sf.py`
>
> </details>
</details>

**Die Unsicherheit auf die Jet-Energie wird bei euch stärker zusammengefasst als bei Jan.**

JES bedeutet **Jet Energy Scale**: Wir wissen die rekonstruierte Energie eines Jets nicht vollkommen genau. Dazu tragen verschiedene Effekte bei, etwa die Detektorkalibrierung und die Zusammensetzung des Jets.

Jan betrachtet viele dieser Beiträge einzeln, beispielsweise:

```text
SinglePionECAL
SinglePionHCAL
AbsoluteMPFBias
AbsoluteScale
…
```

Euer CROWN verwendet dafür **zusammengefasste Gruppen**. Die genannten Beiträge gehören beispielsweise zur Gruppe `Absolute`. Das ist im [CROWN-Code ausdrücklich so angeordnet](~/mnt/work/Embedding/Kingmaker_tauID/KingMaker/CROWN/analysis_configurations/tau/variations.py:616); darunter stehen die zusammengefassten Quellen als `Regrouped_*` bei [Zeile 673](~/mnt/work/Embedding/Kingmaker_tauID/KingMaker/CROWN/analysis_configurations/tau/variations.py:673).

Damit ergibt sich:

| | Einzelne Beiträge beziehungsweise Gruppen | Gesamtvariation `Total` |
|---|---:|---:|
| Jans Konfiguration | 27 | 1 |
| Eure Konfiguration | 11 | 1 |

Jede davon hat eine **Up- und Down-Variante**: bei Jan also 56, bei euch 24 Histogrammvariationen.

**Es wurden also nicht einfach 16 Effekte weggelassen. Ihr verwendet eine andere Gruppierung der JES-Unsicherheit.** Dadurch lassen sich die Beiträge aber nicht mehr genauso einzeln untersuchen wie bei Jan.

Unsere Schleife in SMHTT verwendet bereits alle JES-Variationen, die eure Ntuples enthalten. Der Unterschied entsteht vorher, bei der Konfiguration in CROWN.

> Ähm checke den Code nicht

Ich meine diesen Teil im **CROWN-Code**. Vereinfacht macht er:

```python
if not JES_CONFIG.REGROUPED:
    # Viele kleine Unsicherheitsbeiträge einzeln erzeugen
else:
    # Zusammengefasste Unsicherheitsgruppen erzeugen
```

`REGROUPED` bedeutet hier **„zusammengefasst“**.

- Bei `REGROUPED = False` wird der obere Teil ausgeführt.
- Bei `REGROUPED = True` wird der untere Teil ausgeführt.

**Deine Ntuples enthalten die zusammengefasste Variante.**

Dort steht beispielsweise:

```python
("Absolute", "Regrouped_Absolute")
```

Das bedeutet: **Erzeuge eine Variation namens `Absolute` und verwende dafür die Unsicherheit `Regrouped_Absolute` aus der Kalibrierung.** Diese zusammengefasste Unsicherheit ist dort bereits vorbereitet.

Physikalisch passiert dann beispielsweise Folgendes:

```text
Jet nominal:                 100 GeV
Jet mit Absolute-Up:         101 GeV
Jet mit Absolute-Down:        99 GeV
```

Die Zahlen sind nur ein Beispiel. Die tatsächliche Verschiebung liefert die Kalibrierung.

**Jan erzeugt solche Up/Down-Fälle für viele einzelne Beiträge. Ihr erzeugt sie für größere Gruppen.**

Unsere Schleife in SMHTT liest anschließend einfach die bereits vorhandenen Varianten aus euren Ntuples. **Sie entscheidet nicht über diese Zusammenfassung — das wurde vorher in CROWN festgelegt.**

> Also verwenden wir schon das glecihe wie Jan, nur zusammengefasst ?

**Ja, für JES ist das im Grundsatz richtig:** Jan verwendet viele einzelne Unsicherheitsbeiträge; eure CROWN-Konfiguration verwendet zusammengefasste Gruppen dieser Beiträge.

**Die Zahlen sind aber nicht dieselben:** Jan untersucht 2018, ihr 2024 — dafür gelten unterschiedliche Kalibrierungen.

Ihr berücksichtigt also denselben physikalischen Effekt, **die Unsicherheit der Jet-Energieskala**, mit einer anderen Gruppierung und den Werten für eure Produktion. Unsere SMHTT-Schleife übernimmt alle dafür vorhandenen Varianten.

> Muss ich jetzt run control neu starten ?

**Ja, wenn dein bisheriger Lauf noch mit `0.0/0.0` gestartet wurde.** Für die jetzt eingestellten Energiepunkte von `+20` bis `−20` musst du die Histogramme neu erzeugen.

Im Verzeichnis `smhtt_ul`:

```bash
sh run_control.sh
```

Dabei gilt:

- **Bereits mit `20/−20` gestartet?** Dann keinen zweiten Lauf starten.
- Änderungen am Skript wirken erst beim nächsten Start.
- Bei demselben `TAG` wird die bisherige Histogrammdatei neu geschrieben.
- XSEC und BINNING musst du wegen der geänderten Energiegrenzen nicht wiederholen.

Die Erklärung zur JES-Gruppierung allein erfordert keinen Neustart; entscheidend sind deine geänderten ES-Grenzen.

> was ist hiermit : --special-analysis "TauID_ES"

**Diese Option lässt du aktiviert:**

```bash
--special-analysis "TauID_ES" \
```

Sie sagt dem Produzenten: **„Verwende den Ablauf für die Tau-ID- und Tau-Energieskalenmessung.“**

In deinem angepassten Code aktiviert sie insbesondere:

- die neue Buchung der **2024-Systematiken**;
- den separaten **Embedding-Energiescan**, dessen Grenzen du mit `ES_UP` und `ES_DOWN` vorgibst.

Für deinen gewünschten Lauf gehören deshalb beide Einstellungen zusammen:

```bash
# In run_control.sh:
ES_UP="20.0"
ES_DOWN="-20.0"
```

```bash
# Im CONTROL-Aufruf des Hauptskripts:
--special-analysis "TauID_ES" \
```

**Hier also nichts auskommentieren.**

> und was mit dem  do tt

Du meinst **`--do-emb-tt`**. **Wenn du auch Jans zusätzliche Unsicherheit auf die Top-Verunreinigung im Embedding erzeugen möchtest, aktivierst du diese Option wieder.**

In [emb_tau_id_sfs_ul.sh:162](./smhtt_ul/tau_id_es_measurement/emb_tau_id_sfs_ul.sh:162) soll das Ende des Aufrufs so aussehen:

```bash
... --s TauID_ES --do-emb-tt
```

Also das `#` vor `--do-emb-tt` entfernen.

Physikalisch könnten einige ursprüngliche Embedding-Ereignisse aus Top-Paar-Produktion stammen. Der Code erzeugt dafür zwei zusätzliche Histogramme:

\[
H_{\mathrm{EMB}}^{\mathrm{Variation}}
=H_{\mathrm{EMB}}\pm0{,}1\,H_{\mathrm{TTT}}.
\]

**Das nominale Embedding bleibt dabei unverändert.** Die zusätzlichen Vorlagen zeigen, wie sich die angenommene Top-Verunreinigung auswirkt.

Die **10 % sind die Vorgabe im bestehenden Code**. Diese Unsicherheit entsteht bei `do_estimations.py` und wird deshalb von unserer Schleife über die Ntuple-Variationen nicht automatisch erzeugt.

> aktuell läuft alles noch durch mit dem 0.0, was muss ich ändern für neuen Durchlauf

<details><summary>3 previous messages</summary>

> Ich prüfe die aktuellen Einstellungen und Ausgabepfade, damit der neue Lauf die Ergebnisse des noch laufenden Durchlaufs nicht überschreibt.
>
> <details><summary>Explored 4 files, a search</summary>
>
> - Read `./run_control.sh`
> - Read `./tau_id_es_measurement/emb_tau_id_sfs_ul.sh`
> - Read `./utils/setup_shapes.sh`
> - Searched for `setup_logging|log_file|FileHandler|routine_output|do_estimations.log|logfile|filename=` in `logging_setup_configs.py`
> - Read `./utils/setup_ul_samples.sh`
>
> </details>
>
> <details><summary>Explored 2 files</summary>
>
> - Read `./ntuple_processor/booking.py`
> - Read `./shapes/do_estimations.py`
>
> </details>
</details>

**Lass den aktuellen Lauf fertig werden.** Die ES-Grenzen stehen in deiner gespeicherten Datei bereits auf `20/−20`; der laufende Prozess verwendet weiterhin seine beim Start übergebenen `0/0`.

Für den nächsten Durchlauf:

1. **In [run_control.sh](./smhtt_ul/run_control.sh:12) einen neuen Ausgabe-Tag setzen**, damit die bisherigen Ergebnisse erhalten bleiben:

   ```bash
   TAG="Third_try_Run3_2024C_allSyst_ESscan"
   BIN_TAG="Second_try_Run3_2024C"

   ES_UP="20.0"
   ES_DOWN="-20.0"
   TES_PRECISION="0.1"
   ```

2. **Im [CONTROL-Aufruf, Zeile 151](./smhtt_ul/tau_id_es_measurement/emb_tau_id_sfs_ul.sh:151) die vorhandene Validierung weiterverwenden**, da dieselben Ntuples und Friends eingelesen werden:

   ```bash
   --validation-tag "Second_try_Run3_2024C_allSyst" --binning-tag "${BIN_TAG}" \
   ```

   Das verwendet die vorhandenen Prüfungen der nominalen Samples. Die neuen ES-Vorlagen werden separat vorbereitet.

3. **Für die zusätzliche Embedding-Top-Unsicherheit [Zeile 162](./smhtt_ul/tau_id_es_measurement/emb_tau_id_sfs_ul.sh:162) ersetzen durch:**

   ```bash
   python shapes/do_estimations.py \
       -e "${ERA}" -i "${shapes_rootfile_ctrl}" \
       --do-qcd --do-emb-tt --s TauID_ES \
       --tes_precision "${TES_precision}" \
       --es-up "${ES_up}" --es-down "${ES_down}"
   ```

   `--special-analysis TauID_ES` im Produzenten bleibt aktiviert. Den Filter in `variations.py` lässt du stehen.

4. **Danach im Verzeichnis `smhtt_ul` starten:**

   ```bash
   sh run_control.sh
   ```

Dieser Lauf fordert zusätzlich **400 Embedding-Energiepunkte** an. XSEC und BINNING musst du dafür nicht erneut ausführen.

> **\_2024C_allSyst/Tight/VVLoose/mt/m_vis.root**\
> **rootfile:  Name: data#mt-DM1011_PT40_200#Nominal#m_vis Title: data#mt-DM1011_PT40_200#Nominal#m_vis NbinsX: 10  hash:  data#mt-DM1011_PT40_200#Nominal#m_vis**\
> **Dumbledraw\.dumbledraw - DEBUG - Added histogram QCDEMB to stack stack**\
> **Dumbledraw\.dumbledraw - DEBUG - Added histogram VVJ to stack stack**\
> **Dumbledraw\.dumbledraw - DEBUG - Added histogram TTJ to stack stack**\
> **Dumbledraw\.dumbledraw - DEBUG - Added histogram STJ to stack stack**\
> **Dumbledraw\.dumbledraw - DEBUG - Added histogram ZJ to stack stack**\
> **Dumbledraw\.dumbledraw - DEBUG - Added histogram W to stack stack**\
> **Dumbledraw\.dumbledraw - DEBUG - Added histogram VVL to stack stack**\
> **Dumbledraw\.dumbledraw - DEBUG - Added histogram TTL to stack stack**\
> **Dumbledraw\.dumbledraw - DEBUG - Added histogram STL to stack stack**\
> **Dumbledraw\.dumbledraw - DEBUG - Added histogram ZL to stack stack**\
> **Dumbledraw\.dumbledraw - DEBUG - Added histogram EMB to stack stack**\
> **Dumbledraw\.dumbledraw - DEBUG - Added histogram QCDEMB to stack stack**\
> **Dumbledraw\.dumbledraw - DEBUG - Added histogram VVJ to stack stack**\
> **Dumbledraw\.dumbledraw - DEBUG - Added histogram TTJ to stack stack**\
> **Dumbledraw\.dumbledraw - DEBUG - Added histogram STJ to stack stack**\
> **Dumbledraw\.dumbledraw - DEBUG - Added histogram ZJ to stack stack**\
> **Dumbledraw\.dumbledraw - DEBUG - Added histogram W to stack stack**\
> **Dumbledraw\.dumbledraw - DEBUG - Added histogram VVL to stack stack**\
> **Dumbledraw\.dumbledraw - DEBUG - Added histogram TTL to stack stack**\
> **Dumbledraw\.dumbledraw - DEBUG - Added histogram STL to stack stack**\
> **Dumbledraw\.dumbledraw - DEBUG - Added histogram ZL to stack stack**\
> **Dumbledraw\.dumbledraw - DEBUG - Added histogram EMB to stack stack**\
> **Dumbledraw\.dumbledraw - DEBUG - Added histogram QCDEMB to stack stack**\
> **Dumbledraw\.dumbledraw - DEBUG - Added histogram VVJ to stack stack**\
> **Dumbledraw\.dumbledraw - DEBUG - Added histogram TTJ to stack stack**\
> **Dumbledraw\.dumbledraw - DEBUG - Added histogram STJ to stack stack**\
> **Dumbledraw\.dumbledraw - DEBUG - Added histogram ZJ to stack stack**\
> **Dumbledraw\.dumbledraw - DEBUG - Added histogram W to stack stack**\
> **Dumbledraw\.dumbledraw - DEBUG - Added histogram VVL to stack stack**\
> **Dumbledraw\.dumbledraw - DEBUG - Added histogram TTL to stack stack**\
> **Dumbledraw\.dumbledraw - DEBUG - Added histogram STL to stack stack**\
> **Dumbledraw\.dumbledraw - DEBUG - Added histogram ZL to stack stack**\
> **Dumbledraw\.dumbledraw - DEBUG - Added histogram EMB to stack stack**\
> **Trying to save the created plot**\
> **THStack::BuildStack:0: RuntimeWarning: Histograms with a negative minimum may produce wrong plots**\
> **Info in \<TCanvas::Print>: pdf file output/plots/Second_try_Run3_2024C_allSyst/shapes_ctrl/Tight/VVLoose/emb_classic_DM1011_PT40_200_m_vis.pdf has been created**\
> **Dumbledraw\.dumbledraw - INFO - Created output/plots/Second_try_Run3_2024C_allSyst/shapes_ctrl/Tight/VVLoose/emb_classic_DM1011_PT40_200_m_vis.pdf**\
> **Info in \<TCanvas::Print>: png file output/plots/Second_try_Run3_2024C_allSyst/shapes_ctrl/Tight/VVLoose/emb_classic_DM1011_PT40_200_m_vis.png has been created**\
> **Dumbledraw\.dumbledraw - INFO - Created output/plots/Second_try_Run3_2024C_allSyst/shapes_ctrl/Tight/VVLoose/emb_classic_DM1011_PT40_200_m_vis.png**\
> **Dumbledraw\.rootfile_parser_ntuple_processor_inputshapes - DEBUG - Closing rootfile output/shapes_ctrl/tauid_2024C_mt_all_revised_v2/2024-Second_try_Run3_2024C_allSyst/Tight/VVLoose/mt/m_vis.root**\
> **tau_id_es_measurement/emb_tau_id_sfs_ul.sh: line 187: rhin: command not found**\
> **bash-5.1$&#x20;**\

<details><summary>3 previous messages</summary>

> Die Plots wurden geschrieben. Ich prüfe jetzt den Fehler `rhin: command not found` und ob die Warnung zu negativen Histogrammbins die Darstellung beeinflusst.
>
> <details><summary>Explored a file, a search, a list, ran a command</summary>
>
> - Ran `nl -ba plotting/plot_shapes_control_es_shifts.py | sed -n '208,245p'
> nl -ba plotting/plot_shapes_control_es_shifts.py | sed -n '305,399p'
> nl -ba shapes/estimations/qcd.py | sed -n '1,61p'
> python3 -c 'import importlib.util; print("uproot:", importlib.util.find_spec("uproot") is not None)'`
>
> <details><summary>Explored a file, a search, a list</summary>
>
> - Read `./tau_id_es_measurement/emb_tau_id_sfs_ul.sh`
> - Searched for `rhin|Added histogram|def create_stack|create_stack\(` in `emb_tau_id_sfs_ul.sh`
> - Listed files in `2024-Second_try_Run3_2024C_allSyst`
>
> </details>
>
> </details>
>
> <details><summary>Ran 2 commands</summary>
>
> - Ran `bash -n tau_id_es_measurement/emb_tau_id_sfs_ul.sh
> nl -ba Dumbledraw/Dumbledraw/dumbledraw.py | sed -n '330,346p'
> nl -ba Dumbledraw/Dumbledraw/dumbledraw.py | sed -n '882,910p'
> nl -ba plotting/plot_shapes_control_es_shifts.py | sed -n '274,310p'
> nl -ba shapes/estimations/defaults.py | sed -n '1,126p'`
> - Ran `python3 - <<'PY'
> from pathlib import Path
> import uproot
> import numpy as np
> p=Path('output/shapes_ctrl/tauid_2024C_mt_all_revised_v2/2024-Second_try_Run3_2024C_allSyst/Tight/VVLoose/mt/m_vis.root')
> with uproot.open(p) as f:
>     keys=f.keys(cycle=False)
>     print('root_file', str(p))
>     print('histogram_count', len(keys))
>     print('first_keys', keys[:3])
>     variations=sorted({k.split('#')[2] for k in keys if len(k.split('#'))==4})
>     print('variation_count', len(variations))
>     print('first_variations', variations[:8])
>     print('scan_aliases',len({k.split('#')[0] for k in keys if k.startswith('emb')}))
>     category='DM1011_PT40_200'
>     negative=[]
>     for k in keys:
>         parts=k.split('#')
>         if len(parts)!=4 or parts[2]!='Nominal' or not parts[1].endswith('-'+category):
>             continue
>         h=f[k]
>         if not hasattr(h,'values'): continue
>         vals=h.values(flow=False)
>         bad=np.flatnonzero(vals<0)
>         if len(bad):
>             edges=h.axis().edges()
>             negative.append({'key':k,'integral':float(vals.sum()),'negative_bins':[{'bin':int(i+1),'low':float(edges[i]),'high':float(edges[i+1]),'value':float(vals[i]),'error':float(h.errors()[i])} for i in bad]})
>     print('negative_nominal_histograms_last_category',negative)
>     print('key_top_contamination_count', sum('CMS_emb_ttbar_contamination' in k for k in keys))
> PY`
>
> </details>
</details>

**Der Histogramm- und Plot-Teil ist fertig geworden.** Ich konnte die ROOT-Datei lesen; alle neun Kontrollplots liegen als PNG und PDF vor.

Es gibt zwei getrennte Meldungen:

- **`rhin: command not found`:** Sehr wahrscheinlich wurde das Shellskript während des Laufs gespeichert. Bash liest danach an einer verschobenen Dateiposition weiter und landet mitten im Kommentar `bis hierhin mal machen`. Ich konnte genau diesen Fehler reproduzieren. Im aktuellen Skript steht kein `rhin`-Befehl; die Syntaxprüfung besteht. **Die vorher geschriebenen Ergebnisse werden dadurch nicht beschädigt.** Das Hauptskript künftig vor dem Start fertig bearbeiten und während des Laufs nicht speichern.

- **Warnung zu negativen Bins:** Im gezeigten Plot hat der Beitrag **ZJ** im Bereich **73,52–77,36 GeV** einen Bininhalt von ungefähr **−0,144 ± 0,709**. Solche kleinen negativen Beiträge können durch negative MC-Gewichte entstehen. ROOT warnt, weil gestapelte Histogramme damit Darstellungsprobleme haben können. Die Warnung hat die Produktion nicht abgebrochen.

Die dreifachen `Added histogram`-Meldungen kommen von den drei Unterplots der Abbildung. Die Ereignisse werden dadurch nicht dreifach gezählt.

**Den bisherigen `0/0`-Lauf musst du wegen des abschließenden Shellfehlers nicht wiederholen.** Für den neuen ES-Scan kannst du jetzt die Einstellungen samt neuem `TAG` fertig vorbereiten und anschließend `sh run_control.sh` starten.

> Kann ich den neuen run starten ?

<details><summary>2 previous messages</summary>

> Ich prüfe kurz den neuen Ausgabe-Tag, die ES-Grenzen und die Schalter im CONTROL-Aufruf, bevor du startest.
>
> <details><summary>Explored a search, a list, ran a command</summary>
>
> - Ran `nl -ba run_control.sh | sed -n '9,23p'
> nl -ba tau_id_es_measurement/emb_tau_id_sfs_ul.sh | sed -n '139,172p'
> bash -n tau_id_es_measurement/emb_tau_id_sfs_ul.sh
> sh -n run_control.sh`
>
> <details><summary>Explored a search, a list</summary>
>
> - Listed files in `tauid_2024C_mt_all_revised_v2`
> - Searched for `m_vis\.root$|binning_2024_mt_Second_try_Run3_2024C\.yaml$|2024_mt_.*\.yaml$`
>
> </details>
>
> </details>
</details>

**Die Einstellungen für den ES-Scan passen:** neuer `TAG`, Grenzen `+20/−20`, Schrittweite `0.1` und aktives `TauID_ES`. Beide Shellskripte bestehen die Syntaxprüfung.

Vor dem Start noch beachten:

1. **`--do-emb-tt` ist weiterhin auskommentiert.** Für die zusätzliche Top-Verunreinigungsunsicherheit entfernst du in [Zeile 162](./smhtt_ul/tau_id_es_measurement/emb_tau_id_sfs_ul.sh:162) das `#` davor:
   ```bash
   ... --s TauID_ES --do-emb-tt
   ```

2. **Empfohlen:** Verwende in [Zeile 151](./smhtt_ul/tau_id_es_measurement/emb_tau_id_sfs_ul.sh:151) die vorhandene Validierung:
   ```bash
   --validation-tag "Second_try_Run3_2024C_allSyst" --binning-tag "${BIN_TAG}" \
   ```
   Sonst werden die unveränderten nominalen Samples erneut geprüft.

Danach im Verzeichnis `smhtt_ul`:

```bash
sh run_control.sh
```

**Während des Laufs das Hauptskript nicht bearbeiten oder speichern.**

> warum nur 9 Plots ?? was ist mit den Systeatiken

**Die neun Plots entsprechen den neun Kategorien — nicht der Anzahl der erzeugten Histogramme.**

Der CONTROL-Schritt macht zwei Dinge:

1. **Histogramme erzeugen:** Nominal und die eingeschalteten Systematikvariationen werden in die ROOT-Datei geschrieben. In deinem abgeschlossenen `allSyst`-Lauf habe ich **29.414 Histogramme** gefunden.

2. **Kontrollplots zeichnen:** Die anschließende Schleife zeichnet für jede der neun Kategorien **einen nominalen Daten-/Hintergrundvergleich**, jeweils als PNG und PDF.

Der Plotter wählt in [Zeile 319](./smhtt_ul/plotting/plot_shapes_control_es_shifts.py:319) ausdrücklich:

```python
stype = "Nominal"
```

Die ROOT-Datei enthält daneben beispielsweise:

```text
Nominal
CMS_pileup_2024Up
CMS_pileup_2024Down
…
```

**Diese zusätzlichen Histogramme werden vom aktuellen Plotaufruf nicht gezeichnet.** Ebenso werden die neuen ES-Scanpunkte durch diesen Aufruf nicht automatisch dargestellt.

Auch das graue Band im aktuellen Kontrollplot zeigt **nur die statistische Unsicherheit** der nominalen Hintergrundhistogramme. Die Systematiken werden darin nicht automatisch zusammengefasst.

Um ihre Wirkung sichtbar zu machen, brauchen wir zusätzliche Vergleichsplots: beispielsweise **Nominal, Pileup-Up und Pileup-Down übereinander**, pro Prozess und Kategorie. Die dafür benötigten Histogramme sind bereits gespeichert.

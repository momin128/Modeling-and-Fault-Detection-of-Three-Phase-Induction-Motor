<div align="center">

# Phase-Aware, Explainable and Edge-Deployable Fault Diagnosis of Three-Phase Induction Motors
### Hybrid Machine Learning and Physics-Informed Features under Practical Load Conditions

[![Open three-class notebook in Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/momin128/Modeling-and-Fault-Detection-of-Three-Phase-Induction-Motor/blob/main/notebooks/01_three_class_fault_classification.ipynb)
[![Code: MIT](https://img.shields.io/badge/Code-MIT-blue.svg)](LICENSE)
[![Data: CC BY 4.0](https://img.shields.io/badge/Data-CC%20BY%204.0-lightgrey.svg)](LICENSE-DATA)
![Python 3.10+](https://img.shields.io/badge/Python-3.10%2B-3776AB.svg)
![MATLAB/Simulink](https://img.shields.io/badge/MATLAB-Simulink-orange.svg)

**Viswya Deb Das¹, Udoy Roy Turza¹, Md. Ilius Hasan Pathan¹, Md Shafiul Alam², Shaikh Hasib-Ul Islam¹,
Mohammad Shoaib Shahriar³, Md Shafiullah⁴, Mohammad Mominur Rahman⁵**

<sub>¹ Hajee Mohammad Danesh Science and Technology University, Bangladesh ·
² King Faisal University, Saudi Arabia · ³ University of Hafr Al Batin, Saudi Arabia ·
⁴ King Fahd University of Petroleum and Minerals, Saudi Arabia · ⁵ KTH Royal Institute of Technology, Sweden</sub>

*Manuscript under review. Code, data and results for full reproduction.*

---

</div>

## Summary

Stator inter-turn short circuits and broken rotor bars cause many unplanned outages of industrial
induction motors. This repository contains the data and code of a simulation-driven framework that
**detects, localizes and classifies** these faults in a 45 kW submersible induction motor:

1. The motor is modelled in MATLAB/Simulink in the d–q reference frame, with stator inter-turn and
   broken-rotor-bar faults, and supplied by a voltage source reconstructed from field measurements.
2. Healthy operation and 15 % / 25 % fault severities are simulated for the stator and the rotor.
3. Four classifiers are trained: an ANN, Naive Bayes, an SVM tuned by hybrid particle swarm
   optimization (HPSO+SVM) and a decision tree tuned by a self-organizing genetic algorithm (SOGA+DT).
4. Three extensions:
   * a **phase-aware nine-class model** that identifies fault type, faulted phase and severity at once,
     using the 120° symmetry of the machine;
   * **physics-informed features** (Park vector, current unbalance, slip) explained with **SHAP**;
   * **edge deployment**: the classifiers are exported to dependency-free C code.

<p align="center"><img src="figures/fig01_framework.png" width="85%" alt="Overall framework of the study"></p>
<p align="center"><sub>Fig. 1. Overall framework of the study.</sub></p>

---

## Repository structure

```
├── data/                         Published datasets (stator and rotor), see DATA_SOURCES.md
├── notebooks/
│   ├── 01_three_class_fault_classification.ipynb   ANN, NB, HPSO+SVM, SOGA+DT (Tables 6–8, Figs. 12, 14–18)
│   └── 02_phase_aware_physics_xai_edge.ipynb       Nine-class model, physics features, SHAP, C export (Tables 4, 5, 9–11, Figs. 19–23)
├── src/                          The three-class experiment as plain Python scripts
├── simulink/                     Re-implemented Simulink model of the motor (Fig. 8) and its fault cases
├── results/
│   ├── three_class/              Metrics (JSON), comparison with the paper, Figs. 14–18
│   └── nine_class/               Tables 9–11 as CSV, figures, generated C code and its predictions
├── figures/                      Figures of the paper produced by this code
├── tests/                        Checks on data, results and C code
├── DATA_SOURCES.md               How the data were produced, column definitions, checksums
├── CITATION.cff                  Citation metadata ("Cite this repository" on GitHub)
└── requirements.txt
```

---

## Main results

### Three-class diagnosis (healthy / 15 % / 25 %)

Test accuracy on a shuffled 70/30 split. "Paper" values are those reported in Tables 6 and 7; "rerun"
values come from `notebooks/01_…` or `src/` with seed 42 (`results/three_class/comparison_with_paper.csv`).

| Model | Stator, paper | Stator, rerun | Rotor, paper | Rotor, rerun |
|---|---:|---:|---:|---:|
| ANN | 99.58 % | 99.61 % | 99.83 % | 99.81 % |
| Naive Bayes | 97.90 % | 98.14 % | 88.20 % | 88.36 % |
| **HPSO+SVM** | **99.97 %** | 99.96 % | **99.98 %** | 99.98 % |
| SOGA+DT | 99.95 % | 99.97 % | 99.30 % | 99.94 % |

### Phase-aware nine-class diagnosis

Classes: healthy; stator fault in phase A, B or C at 15 % and 25 %; broken rotor bars at 15 % and 25 %.

| Features | DT | SVM | ANN | NB |
|---|---:|---:|---:|---:|
| Raw (8) | 99.94 % | 99.87 % | 98.69 % | 93.81 % |
| Physics-informed (8) | 99.89 % | 99.74 % | 98.73 % | 93.54 % |
| Raw + physics (16) | **99.96 %** | 99.86 % | 98.92 % | 94.14 % |

With raw + physics features, the decision tree identifies the faulted phase in 99.997 % of
stator-fault samples.

### Edge deployment (plain C, raw + physics features computed on the device)

| Model | Memory | Accuracy | C–Python agreement |
|---|---:|---:|---:|
| DT depth 4 | 0.26 kB | 95.10 % | 100 % |
| DT depth 8 | 1.42 kB | 99.83 % | 100 % |
| DT depth 10 | 1.77 kB | 99.92 % | 100 % |
| DT depth 20 | 2.92 kB | 99.96 % | 99.99 % |
| MLP 16-16-16-9 | 2.85 kB | 99.94 % | 100 % |

Full tables: `results/nine_class/`.

<p align="center">
<img src="figures/fig21_shap.png" width="48%" alt="Mean absolute SHAP value per feature and class">
<img src="figures/fig23_edge_accuracy_vs_memory.png" width="48%" alt="Accuracy versus memory of the C classifiers">
</p>

---

## Physics-informed features

Computed per sample from the three phase currents $i_a, i_b, i_c$, their RMS values
$I_a, I_b, I_c$, the speed $n$ (rpm) and the torque $T$:

| Feature | Definition |
|---|---|
| Park vector modulus | $\lvert i_s \rvert = \sqrt{i_\alpha^2 + i_\beta^2}$, with $i_\alpha = \tfrac{2}{3}\left(i_a - \tfrac{1}{2} i_b - \tfrac{1}{2} i_c\right)$, $i_\beta = (i_b - i_c)/\sqrt{3}$ |
| Mean RMS current | $\bar I = (I_a + I_b + I_c)/3$ |
| Per-phase RMS deviation | $\delta_k = I_k/\bar I - 1$, $k \in \{a, b, c\}$ |
| Current unbalance | $u = \max_k \lvert \delta_k \rvert$ |
| Slip | $s = (n_s - n)/n_s$, $n_s = 3000$ rpm |
| Torque per ampere | $T/\bar I$ |

Phase-B and phase-C stator faults are obtained by relabelling the phases of the phase-A fault data:
$(i_a, i_b, i_c)$ under a phase-B fault equals $(i_c, i_a, i_b)$ under a phase-A fault, and the same
holds for the RMS values. This is exact for a symmetric machine and supply; the small unbalance of the
measured supply moves with the fault.

---

## How to run

### Google Colab (no installation)

Open a notebook with the badge above or with these links, then choose `Runtime → Run all`.
The data are downloaded from this repository automatically.

* [01 – three-class classification](https://colab.research.google.com/github/momin128/Modeling-and-Fault-Detection-of-Three-Phase-Induction-Motor/blob/main/notebooks/01_three_class_fault_classification.ipynb)
* [02 – phase-aware, physics-informed, explainable and edge models](https://colab.research.google.com/github/momin128/Modeling-and-Fault-Detection-of-Three-Phase-Induction-Motor/blob/main/notebooks/02_phase_aware_physics_xai_edge.ipynb)

Each notebook has a `QUICK = True` setting in its first code cell for a fast check run.

### Local

```bash
git clone https://github.com/momin128/Modeling-and-Fault-Detection-of-Three-Phase-Induction-Motor.git
cd Modeling-and-Fault-Detection-of-Three-Phase-Induction-Motor
pip install -r requirements.txt

# three-class experiment as scripts (results go to results/three_class/)
cd src
python run_stats_and_sanity.py
for ds in stator rotor; do
  python run_nb.py $ds; python run_ann.py $ds; python run_hpso_svm.py $ds; python run_soga_dt.py $ds
done
python make_figures.py
cd ..

# checks
pytest tests
```

Each script runs in a few minutes on a laptop CPU. With 8 features there are only 254 possible
feature subsets, so the HPSO and SOGA searches cache the fitness of each subset.

### Simulink model

`simulink/` contains a re-implementation of the motor model of Fig. 8, built from the equations and
parameters in the paper (MATLAB/Simulink only, no extra toolboxes):

```matlab
cd simulink
build_IM_model          % creates IM_fault_model.slx
run_IM_cases(99750)     % healthy, stator 15/25 %, rotor 15/25 % -> generated/*.csv
```

It reproduces the healthy operating point and the trends of the fault cases, but not every published
fault transient. See [`simulink/README.md`](simulink/README.md) for the agreement and the differences.

---

## Limitations

* **Simulated data.** All classes come from one simulation per severity at one load. The classifiers
  have not been tested on measured fault data or at other loads and supply conditions.
* **Random splitting.** Neighbouring samples of the same time series fall into both the training and
  test sets. A 1-nearest-neighbour baseline reaches 99.96 % (stator) and 99.99 % (rotor) under this
  split (`results/three_class/sanity_1nn.json`), so the accuracies are upper bounds for unseen
  operating conditions.
* **Synthetic phase-B and phase-C faults.** They are rotations of the phase-A data, not separate
  simulations.
* **Edge timing.** Inference times were measured on a PC; memory and operation counts are the
  portable figures for a microcontroller.

---

## Citation

If you use the data or code, please cite the paper (details will be updated after publication):

```bibtex
@unpublished{das2026phaseaware,
  title  = {Phase-Aware, Explainable and Edge-Deployable Fault Diagnosis of Three-Phase Induction
            Motors Using Hybrid Machine Learning and Physics-Informed Features under Practical
            Load Conditions},
  author = {Das, Viswya Deb and Turza, Udoy Roy and Pathan, Md. Ilius Hasan and Alam, Md Shafiul
            and Islam, Shaikh Hasib-Ul and Shahriar, Mohammad Shoaib and Shafiullah, Md
            and Rahman, Mohammad Mominur},
  note   = {Manuscript under review},
  year   = {2026},
  url    = {https://github.com/momin128/Modeling-and-Fault-Detection-of-Three-Phase-Induction-Motor}
}
```

## License

Code: [MIT](LICENSE). Data (`data/`) and figures: [CC BY 4.0](LICENSE-DATA).

## Contact

Corresponding author: Mohammad Mominur Rahman, KTH Royal Institute of Technology.
Questions and problems: please open a GitHub issue.

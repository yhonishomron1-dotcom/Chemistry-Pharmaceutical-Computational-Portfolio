# Chemistry, Pharmaceutical Sciences and Laboratory Engineering
## Computational Research and Applied Data Science Portfolio

**Author:** Yhoni Hilton-Shomron  
**Discipline:** Chemistry | Pharmaceutical Sciences | Laboratory Engineering | Scientific Computing  
**Language:** Python  
**Project Type:** Scientific Software Engineering and Computational Research  
**Portfolio:** Eight Python Projects  
**Status:** Research and Educational Demonstrators  
**Last Updated:** December 2026

---

## 1. Project Overview

This repository presents a multidisciplinary computational research portfolio consisting of eight Python-based scientific projects.

The portfolio integrates analytical chemistry, pharmaceutical sciences, laboratory quality management, chemical process engineering, materials science, biotechnology, statistical modelling and scientific software development.

Its primary objective is to demonstrate how scientific principles can be translated into reproducible computational models, analytical workflows and software applications.

The projects explore practical scientific and engineering challenges through:

- Mathematical modelling
- Scientific simulation
- Statistical analysis
- Machine learning
- Process monitoring
- Laboratory informatics
- Quality management
- Risk assessment
- Data visualisation
- Automated software testing

Each project combines scientific methodology with computational implementation, reproducible outputs and critical evaluation.

### Important Scientific Disclaimer

**All datasets used in this portfolio are synthetic.**

The projects demonstrate scientific methods, computational reasoning and software engineering capabilities.

They have not undergone formal validation for regulated environments.

They must not be used for:

- GMP or GxP decision-making
- Pharmaceutical batch release
- Clinical decisions
- Regulatory submissions
- Industrial process control
- Safety-critical operations
- Real chemical hazard assessments

Any application in a regulated or industrial environment would require appropriate verification, validation, risk assessment and supporting experimental evidence.

---

## 2. Portfolio Objectives

The portfolio was developed to demonstrate the integration of scientific knowledge and computational engineering.

The principal objectives are:

1. Translate scientific problems into mathematical and computational models.
2. Develop reproducible Python applications.
3. Apply statistical methods to scientific datasets.
4. Explore machine learning in scientific applications.
5. Demonstrate laboratory quality management concepts.
6. Model pharmaceutical and biopharmaceutical processes.
7. Investigate chemical process monitoring and digital twins.
8. Apply transparent risk assessment methodologies.
9. Evaluate uncertainty, model assumptions and limitations.
10. Demonstrate automated testing and reproducible scientific workflows.

The emphasis is on scientific reasoning, implementation quality and critical evaluation rather than computational performance alone.

---

## 3. Project Directory

| Project | Title | Scientific Discipline | Python Entry Point |
|---|---|---|---|
| 01 | Analytical Chemistry Data Intelligence | Analytical Chemistry | `src/analytical.py` |
| 02 | Spectroscopy and Materials Characterisation | Spectroscopy and Chemometrics | `src/spectroscopy.py` |
| 03 | Laboratory Quality Management System | Laboratory Informatics and QA | `src/lqms.py` |
| 04 | Chemical Process Monitoring Digital Twin | Chemical Process Engineering | `src/twin.py` |
| 05 | Materials Characterisation and Predictive Analytics | Materials Science and Machine Learning | `src/materials.py` |
| 06 | Biopharmaceutical Process Analytics | Biotechnology and Bioprocess Engineering | `src/bioprocess.py` |
| 07 | Pharmaceutical Formulation and Dissolution Analytics | Pharmaceutical Sciences | `src/dissolution.py` |
| 08 | Chemical Safety and Intelligence | Chemical Safety and Risk Management | `src/chemsafety.py` |

---

# 4. Detailed Project Descriptions

## Project 01: Analytical Chemistry Data Intelligence

### Overview

This project demonstrates computational approaches to analytical chemistry data processing and simulated HPLC method evaluation.

It explores the transformation of chromatographic signals into quantitative analytical results.

### Key Capabilities

- Simulated HPLC-UV chromatograms
- Chromatographic baseline correction
- Peak detection and integration
- Calibration curve generation
- Linear regression
- Detection and quantitation limit estimation
- Analytical precision assessment
- Recovery analysis
- Out-of-specification identification
- Measurement uncertainty evaluation

### Scientific Methods

The project applies:

- Ordinary least-squares regression
- Asymmetric least-squares baseline correction
- Savitzky-Golay smoothing
- Analysis of variance
- Statistical confidence intervals
- Residual analysis

### Scientific Relevance

The project demonstrates analytical concepts associated with pharmaceutical testing, analytical method development and laboratory data interpretation.

**Limitation:** All chromatographic data are simulated and do not establish performance on real analytical instruments.

---

## Project 02: Spectroscopy and Materials Characterisation

### Overview

This project investigates computational analysis of simulated spectroscopic data.

It demonstrates how spectral preprocessing, multivariate analysis and statistical learning can support material characterisation.

### Key Capabilities

- Simulated infrared spectroscopy
- Spectral baseline correction
- Signal smoothing
- Spectral normalisation
- Peak identification
- Principal Component Analysis
- K-means clustering
- Spectral classification
- UV-visible spectroscopy simulation
- Beer-Lambert law modelling

### Scientific Methods

- Principal Component Analysis (PCA)
- Logistic regression
- K-means clustering
- Standard Normal Variate preprocessing
- Cross-validation
- Multivariate statistical analysis

### Scientific Relevance

Potential application areas include:

- Polymer characterisation
- Materials identification
- Pharmaceutical spectroscopy
- Chemical quality control
- Analytical method development

**Limitation:** Classification performance is demonstrated using synthetic spectra rather than independently measured spectral libraries.

---

## Project 03: Laboratory Quality Management System

### Overview

This project demonstrates a Python-based laboratory quality management application.

The system models selected laboratory information management and quality assurance workflows.

### Key Capabilities

- Laboratory sample registration
- Analytical result management
- Equipment calibration monitoring
- Reagent inventory records
- Out-of-specification detection
- Out-of-trend identification
- Deviation management
- Corrective and Preventive Action tracking
- Change-control records
- Controlled-document records
- Role-based permissions
- Electronic signature concepts
- Tamper-evident audit trails

### Technology

- Python
- FastAPI
- Pydantic
- SQLite
- REST API architecture
- SHA-256 hashing

### Quality Management Concepts

The project explores principles associated with:

- ALCOA+ data integrity
- GMP
- ISO/IEC 17025
- EU GMP Annex 11
- 21 CFR Part 11
- CAPA management
- Laboratory traceability

These frameworks inform the demonstrator's design.

**Regulatory compliance is not claimed.**

### Technical Limitation

The demonstration uses request headers for user identity and role selection.

This does not provide production-grade authentication or authorisation.

A regulated implementation would require additional controls, formal validation and documented quality procedures.

---

## Project 04: Chemical Process Monitoring Digital Twin

### Overview

This project develops a computational digital twin of a simplified chemical processing system.

The simulation examines process dynamics, temperature regulation, fault detection and monitoring performance.

### Key Capabilities

- Dynamic process simulation
- Mass and energy balance calculations
- Temperature control
- PI controller implementation
- Process disturbance simulation
- Equipment degradation scenarios
- Statistical Process Control
- Alarm generation
- Process capability analysis
- Fault detection

### Scientific Methods

The project uses:

- Differential equations
- Energy balance modelling
- Proportional-integral control
- Statistical Process Control
- Process capability indices
- Residual-based monitoring

### Example Applications

- Chemical manufacturing
- Process engineering
- Pharmaceutical production
- Manufacturing process monitoring
- Process fault investigation

### Scientific Limitation

The simulation assumes simplified process behaviour, including ideal mixing and constant material properties.

It is not a validated industrial digital twin.

---

## Project 05: Materials Characterisation and Predictive Analytics

### Overview

This project investigates the application of machine learning and statistical analysis to simulated materials science datasets.

The objective is to evaluate material classification and anomaly detection methods.

### Material Categories

- Polymers
- Alloys
- Ceramics
- Composites

### Analysed Properties

- Density
- Young's modulus
- Tensile strength
- Hardness
- Thermal conductivity

### Machine Learning Methods

- Random Forest
- Logistic Regression
- Cross-validation
- Feature importance analysis
- Isolation Forest
- Robust Mahalanobis distance
- Statistical correlation analysis

### Key Capabilities

- Material classification
- Predictive analytics
- Anomaly detection
- Feature importance assessment
- Model comparison
- Statistical evaluation

### Scientific Limitation

The models are evaluated using synthetic material properties.

Their reported classification performance does not establish generalisation to independently measured industrial materials.

---

## Project 06: Biopharmaceutical Process Analytics

### Overview

This project models selected downstream biopharmaceutical processing operations.

It focuses on chromatography, protein purification and process performance analysis.

### Key Capabilities

- Protein A chromatography simulation
- Breakthrough curve modelling
- Dynamic Binding Capacity estimation
- DBC10 calculation
- Chromatography residence-time analysis
- Resin ageing simulation
- Product yield evaluation
- Host-cell protein clearance analysis
- Ion-exchange chromatography modelling
- Chromatographic pooling optimisation

### Scientific Methods

- Thomas breakthrough model
- Non-linear regression
- Numerical integration
- Statistical trend analysis
- Process yield calculations
- Chromatographic resolution analysis

### Industrial Relevance

The scientific principles are relevant to:

- Monoclonal antibody purification
- Downstream bioprocess development
- Chromatography process optimisation
- Biopharmaceutical manufacturing science
- Process analytical development

### Scientific Limitation

The chromatography data are synthetic.

The models do not establish performance for a commercial chromatography resin or validated biopharmaceutical process.

---

## Project 07: Pharmaceutical Formulation and Dissolution Analytics

### Overview

This project investigates computational approaches to pharmaceutical dissolution testing and stability analysis.

It demonstrates how mathematical models and statistical methods can be applied to simulated pharmaceutical formulation data.

### Key Capabilities

- Tablet dissolution simulation
- Dissolution profile comparison
- Similarity factor calculation
- Release kinetics modelling
- Statistical equivalence assessment
- Bootstrap analysis
- Simplified dissolution acceptance decisions
- Pharmaceutical stability modelling
- Shelf-life estimation

### Scientific Methods

- Weibull release model
- Zero-order kinetics
- First-order kinetics
- Higuchi model
- Korsmeyer-Peppas model
- Similarity factor f2
- Regression analysis
- Confidence intervals
- Akaike Information Criterion

### Pharmaceutical Relevance

The project demonstrates concepts relevant to:

- Pharmaceutical formulation development
- Dissolution method evaluation
- Drug release modelling
- Product stability studies
- Pharmaceutical data analysis

### Scientific Limitation

The dissolution acceptance procedure is simplified for educational purposes.

The stability estimates are statistical demonstrations and must not be interpreted as validated pharmaceutical shelf-life claims.

---

## Project 08: Chemical Safety and Intelligence

### Overview

This project demonstrates a computational framework for chemical inventory management and illustrative chemical risk assessment.

It combines chemical hazard information, exposure scoring and laboratory safety workflows.

### Key Capabilities

- Chemical inventory management
- Hazard statement parsing
- GHS pictogram identification
- Chemical hazard scoring
- Exposure assessment
- Semi-quantitative risk classification
- Chemical storage compatibility checks
- Safety Data Sheet review tracking
- Incident reporting
- CAPA generation
- Risk visualisation

### Scientific Concepts

- Chemical hazard classification
- Exposure assessment
- Risk matrices
- Chemical segregation
- Laboratory safety management
- Incident investigation

### Relevant Frameworks

- COSHH
- GHS
- CLP
- Laboratory chemical safety principles

### Critical Safety Limitation

**All chemical hazard scores and exposure assessments are illustrative.**

They must not be used to make actual laboratory safety decisions.

Real chemical assessments must use current supplier Safety Data Sheets, appropriate exposure information and a suitable and sufficient risk assessment.

---

# 5. Technology Stack

The portfolio uses a Python-based scientific computing environment.

| Technology | Application |
|---|---|
| Python | Primary programming language |
| NumPy | Numerical computation |
| SciPy | Scientific algorithms and optimisation |
| pandas | Data processing and analysis |
| Matplotlib | Scientific visualisation |
| scikit-learn | Machine learning |
| FastAPI | Laboratory quality management API |
| Pydantic | Data validation |
| SQLite | Demonstration database |
| pytest | Automated software testing |

Additional dependencies are documented in `requirements.txt`.

---

# 6. Repository Structure

The repository follows a modular project organisation.

```text
Chemistry-Pharmaceutical-Computational-Portfolio/
│
├── README.md
├── requirements.txt
├── conftest.py
├── run_all.py
│
├── Project_01_Analytical_Chemistry/
│   ├── src/
│   ├── tests/
│   ├── outputs/
│   └── data/
│
├── Project_02_Spectroscopy/
│   ├── src/
│   ├── tests/
│   ├── outputs/
│   └── data/
│
├── Project_03_Laboratory_QMS/
│   ├── src/
│   ├── tests/
│   ├── outputs/
│   └── data/
│
├── Project_04_Digital_Twin/
│   ├── src/
│   ├── tests/
│   ├── outputs/
│   └── data/
│
├── Project_05_Materials_Analytics/
│   ├── src/
│   ├── tests/
│   ├── outputs/
│   └── data/
│
├── Project_06_Biopharma_Analytics/
│   ├── src/
│   ├── tests/
│   ├── outputs/
│   └── data/
│
├── Project_07_Dissolution_Analytics/
│   ├── src/
│   ├── tests/
│   ├── outputs/
│   └── data/
│
├── Project_08_Chemical_Safety/
│   ├── src/
│   ├── tests/
│   ├── outputs/
│   └── data/
│
└── Documentation/
    └── build_portfolio.py
```

The directory names above illustrate the documented project organisation. Consult the repository for the exact folder names.

---

# 7. Installation

## Prerequisites

- Python
- pip
- Git
- A suitable Python development environment

## Clone the Repository

```bash
git clone https://github.com/yhonishomron1-dotcom/Chemistry-Pharmaceutical-Computational-Portfolio.git
```

Navigate into the project directory:

```bash
cd Chemistry-Pharmaceutical-Computational-Portfolio
```

## Create a Virtual Environment

```bash
python -m venv .venv
```

Activate the environment.

### Windows

```bash
.venv\Scripts\activate
```

### Linux / macOS

```bash
source .venv/bin/activate
```

## Install Dependencies

```bash
pip install -r requirements.txt
```

---

# 8. Running the Portfolio

## Run All Projects

Execute:

```bash
python run_all.py
```

The main runner is designed to execute the automated tests and generate project outputs, including figures, CSV evidence and the portfolio PDF.

## Run Automated Tests

```bash
python -m pytest -q
```

## Generate the Portfolio Document

```bash
python Documentation/build_portfolio.py
```

## Individual Projects

Each project's implementation provides:

```python
run()
```

for producing computational results, and:

```python
make_figures()
```

for generating scientific visualisations.

Refer to the corresponding project module for its required arguments and execution context.

---

# 9. Laboratory Quality Management API

Project 03 implements a FastAPI-based demonstration application.

From the relevant source directory, launch the application using:

```bash
uvicorn lqms:app
```

The API demonstrates laboratory record management and selected quality workflows.

Requests use demonstration headers:

```text
X-User
X-Role
```

These headers are intended for testing and demonstration.

**They are not a secure substitute for authentication or identity management.**

The application must not be deployed as a production laboratory quality management system without substantial additional engineering and validation.

---

# 10. Software Verification

Automated testing is an important component of the portfolio.

The accompanying technical documentation reports the following test results:

| Project | Automated Tests | Reported Passing |
|---|---:|---:|
| Analytical Chemistry | 5 | 5 |
| Spectroscopy | 4 | 4 |
| Laboratory QMS | 4 | 4 |
| Digital Twin | 6 | 6 |
| Materials Analytics | 4 | 4 |
| Biopharmaceutical Analytics | 5 | 5 |
| Pharmaceutical Dissolution | 5 | 5 |
| Chemical Safety | 6 | 6 |
| **Total** | **39** | **39** |

These results are reported in the project documentation.

Users should run the test suite in their own environment to verify the current repository state.

## Verification Versus Validation

Software verification asks:

**Does the implementation behave according to its specified requirements?**

Validation asks:

**Is the system suitable for its intended real-world application?**

Passing automated tests does not establish regulatory compliance, industrial suitability or scientific validity.

---

# 11. Reproducibility

Reproducibility is a central design principle.

The projects use:

- Synthetic datasets
- Defined mathematical models
- Documented assumptions
- Fixed random seeds
- Automated tests
- Reproducible computational workflows
- Generated figures and tables
- Critical evaluation of results

The portfolio is designed to allow users to reproduce its computational demonstrations.

Reproducibility of synthetic results does not establish accuracy on real-world datasets.

---

# 12. Scientific Methodology

The projects follow a common scientific workflow:

1. Define the scientific problem.
2. Identify relevant scientific principles.
3. Develop mathematical assumptions.
4. Implement the computational model.
5. Generate synthetic datasets.
6. Execute simulations or analytical procedures.
7. Apply statistical analysis.
8. Evaluate model performance.
9. Generate scientific visualisations.
10. Identify uncertainty and limitations.

This approach emphasises transparent scientific reasoning and reproducible computational methods.

---

# 13. Scientific Limitations

The portfolio has several important limitations.

## Synthetic Data

All datasets are generated computationally.

They do not represent independently measured experimental results.

## Simplified Models

Some simulations use idealised assumptions that may not accurately represent complex industrial systems.

## Machine Learning

Classification accuracy on synthetic datasets does not establish performance on real samples.

## Regulatory Validation

The software has not undergone formal computerised-system validation.

## Safety Assessment

Chemical hazard scores and safety classifications are illustrative and must not replace professional risk assessment.

## Industrial Deployment

The applications are not production-ready systems.

Additional engineering, security, testing and validation would be required before industrial use.

---

# 14. Potential Research Applications

The portfolio demonstrates computational methods relevant to several scientific and technical fields.

### Analytical Chemistry

- Chromatographic data processing
- Method performance assessment
- Statistical evaluation

### Pharmaceutical Sciences

- Dissolution modelling
- Stability analysis
- Pharmaceutical data interpretation

### Biotechnology

- Protein purification modelling
- Chromatography analytics
- Process yield analysis

### Laboratory Informatics

- Laboratory record management
- Data integrity concepts
- Quality workflows

### Process Engineering

- Digital twins
- Process simulation
- Statistical process monitoring

### Materials Science

- Predictive modelling
- Materials classification
- Anomaly detection

### Chemical Safety

- Hazard information management
- Risk assessment concepts
- Chemical inventory analysis

---

# 15. Future Development

Future development priorities include:

### Real Experimental Data

Integrate independently measured scientific datasets and laboratory instrument exports.

### Analytical Chemistry

Extend calibration methods, robustness studies and system suitability evaluation.

### Laboratory QMS

Investigate secure authentication, PostgreSQL, electronic signature controls and formal validation documentation.

### Digital Twins

Develop more advanced fault detection, predictive maintenance and process monitoring.

### Materials Science

Evaluate models using independent experimental datasets and investigate predictive uncertainty.

### Biopharmaceutical Processing

Explore more detailed chromatography models and experimentally measured breakthrough data.

### Pharmaceutical Sciences

Investigate multivariate dissolution analysis and additional stability modelling approaches.

### Chemical Safety

Extend compatibility checks and explore more comprehensive risk assessment methodologies.

### Software Engineering

Investigate:

- Continuous integration
- Containerisation
- Automated documentation
- Version-controlled releases
- Expanded test coverage
- Reproducible deployment environments

---

# 16. Professional Relevance

This portfolio demonstrates the integration of laboratory science and computational engineering.

It provides evidence of applied skills in:

- Scientific Python programming
- Mathematical modelling
- Statistical analysis
- Machine learning
- Laboratory quality systems
- Scientific data management
- Process simulation
- Pharmaceutical sciences
- Technical documentation
- Software verification
- Critical scientific evaluation

The projects are intended to demonstrate transferable computational capabilities alongside established scientific and laboratory expertise.

---

# 17. Documentation

Detailed scientific explanations, mathematical methods, figures, results and limitations are provided in:

**Chemistry_Laboratory_Portfolio.pdf**

The portfolio document includes:

- Scientific background
- Model assumptions
- Computational methods
- Results and visualisations
- Statistical analysis
- Critical evaluation
- Testing summaries
- Future development priorities
- Scientific references

Readers are encouraged to review the full document alongside the Python source code.

---

# 18. Author

## Yhoni Hilton-Shomron

Scientific, Technical and Innovation Professional

Professional interests include:

- Analytical Chemistry
- Pharmaceutical Sciences
- Laboratory Quality Assurance
- Scientific Computing
- Artificial Intelligence
- Machine Learning
- Digital Transformation
- Digital Twins
- Laboratory Informatics
- Scientific Software Engineering

### GitHub

https://github.com/yhonishomron1-dotcom

---

# 19. Responsible Use

This repository is provided for scientific education, computational demonstration and professional portfolio purposes.

The software and accompanying datasets are not validated for commercial, clinical, regulatory or safety-critical use.

Users are responsible for independently assessing the suitability of any methods or code before applying them to real-world problems.

No regulatory approval, certification or industrial validation is implied.

---

# 20. Final Statement

This portfolio represents an interdisciplinary approach to scientific problem-solving.

By combining chemistry, pharmaceutical science, laboratory engineering, statistical analysis and Python programming, it demonstrates how scientific expertise can be extended through computational methods.

The central philosophy is:

**Scientific computing should not simply generate results. It should produce reproducible evidence, transparent assumptions and conclusions that recognise the limitations of the underlying models.**

---

**Author:** Yhoni Hilton-Shomron  
**Portfolio:** Chemistry, Pharmaceutical Sciences and Laboratory Engineering  
**Year:** 2026  
**Status:** Computational Research Demonstrators

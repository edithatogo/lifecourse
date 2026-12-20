# `lifecourse` Microsimulation Model

## Overview

lifecourse is a comprehensive microsimulation model designed to evaluate the cost-effectiveness and budget impact of interventions related to a specific health condition. It simulates individual life courses over a defined time horizon, incorporating demographic events, disease progression, associated costs, and quality-adjusted life years (QALYs). The model is built with a modular Python package structure and leverages Dask for efficient parallel processing of simulations, particularly for probabilistic sensitivity analysis.

## Features

-   **Microsimulation Core:** Simulates individual life trajectories, including age progression, mortality, fertility, and diagnosis.
-   **Economic Evaluation:** Calculates health, education, social care, and employment-related costs, as well as QALYs.
-   **Parameter Uncertainty:** Incorporates probabilistic sampling of uncertain parameters from various statistical distributions (Beta, Gamma, Lognormal, Normal, Uniform).
-   **Scenario Analysis:** Supports running deterministic and subgroup scenarios defined in external YAML configuration files, allowing for flexible definition of intervention yields, familial prevalence, age-at-test, and time horizons.
-   **Probabilistic Sensitivity Analysis (PSA):** Performs Monte Carlo simulations to quantify the impact of parameter uncertainty on outcomes, utilizing Dask for parallel execution.
-   **Comprehensive Visualizations:** Generates a suite of plots for economic evaluation and sensitivity analysis:
    -   Cost-Effectiveness Plane
    -   Cost-Effectiveness Acceptability Curve (CEAC)
    -   Expected Value of Perfect Information (EVPI)
    -   Expected Net Monetary Benefit (ENMB) Curve
    -   One-Way Sensitivity (Tornado) Analysis
    -   Cost-Mix Stacked Area Plots (Prospective and Retrospective arms)
    -   PSA Histograms for Incremental Cost and QALYs
    -   Cost-Effectiveness Acceptability Frontier (CEAF)
    -   Sensitivity to Familial ID Prevalence
    -   Expected Value of Partial Perfect Information (EVPPI) Curves
-   **Budget Impact Analysis:** Estimates the incremental budget impact of interventions over a 5-year horizon.
-   **Equity Analysis:** Assesses the distribution of outcomes by socioeconomic quintile.
-   **Publication Comparison:** Facilitates comparison of simulation results with external published data.

## Project Structure

The project is organized into a modular Python package to enhance maintainability, reusability, and scalability:

```
lifecourse/
├── src/
│   └── lifecourse/
│       ├── __init__.py
│       ├── cli.py
│       ├── main.py
│       ├── data_loader.py
│       ├── model/
│       │   ├── __init__.py
│       │   ├── parameters.py
│       │   ├── cohort.py
│       │   └── population_system.py
│       └── analysis/
│           ├── __init__.py
│           ├── run_helpers.py
│           ├── plotting.py
│           └── advanced_analysis.py
├── config/
│   ├── simulation_configs.py
│   ├── scenarios.yaml
│   └── config_loader.py
├── results/              # All generated output CSVs and plots
├── tests/                # Unit and integration tests
├── archive/              # Contains older versions of notebooks and scripts
│   └── old_notebooks/
├── .gitignore
├── LICENSE
├── README.md
├── ROADMAP.md
└── CHANGELOG.md
```

### Module Breakdown:

-   **`src/lifecourse/model/parameters.py`**: Defines all global constants, fixed parameters, and the statistical distributions for uncertain parameters used in the microsimulation. It also includes helper functions for parameter sampling.
-   **`src/lifecourse/model/cohort.py`**: Contains functions responsible for generating the initial synthetic population cohort based on demographic distributions and other baseline characteristics.
-   **`src/lifecourse/model/population_system.py`**: Implements the core logic of the microsimulation. This class manages the population state and defines the annual step-by-step processes, including mortality, fertility, diagnosis, and the calculation of costs and QALYs for each individual.
-   **`src/lifecourse/analysis/run_helpers.py`**: Provides high-level functions (`run_sim` and `run_scenario`) to orchestrate the execution of the microsimulation model for different analytical purposes (e.g., single runs, scenario comparisons, data collection for detailed outputs).
-   **`src/lifecourse/analysis/plotting.py`**: Contains functions for generating various plots and visualizations for economic evaluation and sensitivity analysis.
-   **`src/lifecourse/analysis/advanced_analysis.py`**: Implements advanced analytical methods including calibration, structural uncertainty analysis, and equity analysis.
-   **`src/lifecourse/cli.py`**: Command-line interface for running individual scenarios with various options.
-   **`src/lifecourse/main.py`**: The primary entry point for the full simulation and analysis workflow, orchestrating the entire analysis pipeline.
-   **`src/lifecourse/data_loader.py`**: Utilities for loading and processing external data files and scenario configurations.
-   **`config/`**: Contains configuration files and loaders for simulation settings and scenario definitions.

## Installation

Install the checked-out repository with Python 3.15.1:

```bash
python -m pip install .
```

## Usage

After installation, you can run the simulation from your terminal using the provided command-line entry points.

### Full Simulation and Analysis

Run the complete simulation and analysis workflow:

```bash
lifecourse-main
```

Output files (e.g., `deterministic_summary.csv`, `psa_samples.csv`, and various `.png` plots) will be saved in the `results/` directory.

### Running with specific configurations

You can specify a predefined configuration (e.g., `MINIMAL_TEST_CONFIG`) or provide an external YAML configuration file:

```bash
lifecourse-main --config_name MINIMAL_TEST_CONFIG
```

### Individual Scenario Runs

For quick scenario testing, use the CLI interface:

```bash
lifecourse-cli base --pop-size 100 --debug
```

```bash
python -m lifecourse.main --config_name MINIMAL_TEST_CONFIG
```

Or with a custom YAML file:

```bash
python -m lifecourse.main --config_file path/to/your_config.yaml
```

### Command Line Interface (CLI) for Scenarios

You can also run a specific scenario using the lightweight CLI:

```bash
python -m lifecourse.cli base --pop-size 100
```

This reads `config/scenarios.yaml` and prints the incremental cost, QALY, and ICER for the chosen scenario.

## Running Tests

Ensure all dependencies are installed before executing the test suite. In a
clean environment, install packages from `requirements.txt`:

```bash
pip install -r requirements.txt
```

Once the dependencies are installed, run the tests with:

```bash
pytest
```

If any required packages are missing, `pytest` will raise `ImportError`
messages during test collection.

### Testing with the CI Python version

The package supports Python 3.15, and CI uses Python 3.15.1. Install that
interpreter before running tox:

```bash
python -m pip install tox
tox                    # Python 3.15.1 tests and lint checks
tox -e py315           # Tests only
tox -e lint            # Formatting and lint checks
tox -e coverage        # Tests with coverage reports
tox -e py315 -- -m "not slow"  # Exclude the marked performance test
```

Tox fails if the required interpreter is unavailable. It installs the package
and the dependencies from `requirements.txt` in isolated environments.
GitHub Actions runs the test suite through `.github/workflows/ci.yml`.

### Debugging QALY calculations

Install the current package before running the relocated diagnostic utility:

```bash
python -m pip install -e .
python scripts/debug_qaly.py
```

The former `run_tests.py` is retained in `archive/` as a historical reference.
Use `pytest` or tox for the maintained test suite.

### Scenario Overrides

Values in `config/scenarios.yaml` modify the base parameters. Numeric overrides
within ±0.5 are treated as relative adjustments and added to the existing value.
Larger magnitudes replace the value entirely. Non-numeric entries are always
applied as absolute overrides.

Example entries from `config/scenarios.yaml`:

```yaml
scenarios:
  high_familial_prop:
    familial_prop: +0.05  # relative increase to the base value
    yield_wgs: null
  high_coverage:
    yield_wgs: 0.70       # absolute override for the parameter
```
You can also define a `scenario_grid` section to automatically generate combinations of parameter values. Each combination forms a scenario named using the parameter names and values.

## Roadmap

For future development plans and upcoming features, please refer to the [ROADMAP.md](ROADMAP.md) file.

## Changelog

For a detailed history of changes and updates, please refer to the [CHANGELOG.md](CHANGELOG.md) file.

## License

This project is licensed under the [LICENSE](LICENSE) file.

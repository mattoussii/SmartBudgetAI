<div align="center">
<img src="docs/screenshots/logo.webp" width="128" alt="SmartBudgetAI gold cat logo" />

# SmartBudgetAI

![Status](https://img.shields.io/badge/Status-In%20development-0D9488?style=for-the-badge)
![Python](https://img.shields.io/badge/Python-3776AB?style=flat-square&logo=python&logoColor=white)
![Django](https://img.shields.io/badge/Django-092E20?style=flat-square&logo=django)
![Machine Learning](https://img.shields.io/badge/Forecasting-Moving%20Average-164E63?style=flat-square)

[Engineering portfolio](https://aymen-mattoussi-portfolio.pages.dev) · [Author profile](https://github.com/mattoussii)
</div>

## Overview

SmartBudgetAI is an engineering project exploring how personal finance management can be enhanced with machine learning. Its goal is to bring transaction tracking, monthly budgets, financial analytics and predictive insights into a single web application.

The project is under active development. The current repository contains the core Django application and financial data models; the full forecasting and export modules are not yet included.

## Application preview

The application walkthrough covers sign-up, login, the financial dashboard, transactions, categories, budgets, and AI Forecasts. The forecasting screen identifies its method as **Baseline Moving Average v1.0**, displays projected income, expenses and balance, and records prediction history. This is a statistical baseline, not evidence of a trained advanced ML model or measured prediction accuracy.

The application screenshots represent a newer development state than this public source snapshot. Forecasting and export source modules still need to be synchronized with GitHub. Other pages remain under refinement.

### Illustrated project report

[Open the 15-page illustrated report](docs/SmartBudgetAI_Project_Report_Illustrated.pdf). It covers the app walkthrough, Django class diagram, moving-average calculation, forecast screens, optional ML pipeline, and backtest notes.

### Screenshots

Click any preview to open the full image.

| Financial dashboard | Transactions |
| :---: | :---: |
| [<img src="docs/screenshots/dashboard.webp" width="320" alt="Financial dashboard">](docs/screenshots/dashboard.webp) | [<img src="docs/screenshots/transactions.webp" width="320" alt="Transactions">](docs/screenshots/transactions.webp) |

| Budgets | Categories |
| :---: | :---: |
| [<img src="docs/screenshots/budgets.webp" width="320" alt="Budgets">](docs/screenshots/budgets.webp) | [<img src="docs/screenshots/categories.webp" width="320" alt="Categories">](docs/screenshots/categories.webp) |

| AI Forecasts | Login |
| :---: | :---: |
| [<img src="docs/screenshots/forecast.webp" width="320" alt="AI Forecasts">](docs/screenshots/forecast.webp) | [<img src="docs/screenshots/login.webp" width="320" alt="Login">](docs/screenshots/login.webp) |

| Sign-up |  |
| :---: | :---: |
| [<img src="docs/screenshots/get-started.webp" width="320" alt="Sign-up">](docs/screenshots/get-started.webp) |  |

## Current implementation

| Area | Repository evidence |
|---|---|
| Authentication | Signup, login and logout routes and templates |
| Transactions | Income/expense models, listing, creation, editing and deletion views |
| Categories | User-specific income and expense categories |
| Budgets | Monthly category budget models and management views |
| Dashboard | Financial summary and dashboard template |
| Forecast storage | Forecast model for periods, predicted and actual amounts, model metadata and status |
| Exports | CSV and Excel routes are declared; supporting module is missing |
| ML forecasting | Integration points exist; forecasting implementation is not included |

## Application architecture

The diagram describes the current application structure and planned integration, not a deployed system.

```mermaid
flowchart TD
    U[User] --> W[Django views and templates]
    W --> A[Authentication]
    W --> C[Finance core]
    C --> D[Account, Category, Transaction, Budget models]
    C --> S[Financial dashboard]
    F[Planned ML forecasting module] -.-> M[Forecast model]
    M -.-> S
    E[Pending export module] -.-> C
```

## Technology stack

- **Backend:** Python, Django, Django ORM
- **Frontend:** HTML templates, CSS
- **Data and ML dependencies:** NumPy, pandas, scikit-learn (listed in requirements; ML implementation not yet verified)
- **Data modeling:** Decimal monetary values, relational models and database constraints
- **Version control:** Git and GitHub

## Repository structure

```text
SmartBudgetAI/
├── config/             # Django configuration and URL routing
├── core/               # Finance models, forms and views
├── static/css/         # Modular styling
├── templates/          # Dashboard, authentication and finance screens
├── docs/               # Project documentation assets
├── manage.py
└── requirements.txt
```

## Getting started

This repository is a development snapshot, not a verified runnable release. Before starting the server, restore the missing `forecasting` package and `core/views_export.py` module, review local configuration, and confirm that the pinned dependencies are installable.

Once those prerequisites are satisfied, the intended local Django workflow is:

```bash
git clone https://github.com/mattoussii/SmartBudgetAI.git
cd SmartBudgetAI
python -m venv .venv
# Linux/macOS: source .venv/bin/activate
# Windows PowerShell: .venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python manage.py check
python manage.py migrate
python manage.py runserver
```

These commands have not been executed against this snapshot. Do not deploy with development settings or real personal financial data.

## Development roadmap

- [ ] Restore and validate missing forecasting and export modules.
- [ ] Verify a clean installation and document environment configuration.
- [ ] Synchronize the moving-average forecasting implementation and evaluate its predictions using historical data.
- [ ] Explore automatic expense classification and unusual expense detection.
- [ ] Develop personalized budget recommendations.
- [ ] Add automated tests, and evaluation metrics.

## Engineering focus

The project explores relational financial data modeling, Django application design, data aggregation, and the integration of predictive models into user-facing software. No model accuracy, production deployment or performance results are claimed at this stage.

## Author

**Aymen Mattoussi** — Applied Data Science & AI.

[Portfolio](https://aymen-mattoussi-portfolio.pages.dev) · [LinkedIn](https://www.linkedin.com/in/aymen-mattoussi-91383a23b/)

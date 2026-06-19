# Contributing to Supermarket Cabinet Temperature Analysis

Thank you for contributing! This guide will help you maintain code quality standards.

## Code Quality Standards

This project uses automated code quality checks via GitHub Actions. All code must pass these checks before being merged.

### Tools Used

- **Black**: Code formatter (120 char line length)
- **isort**: Import statement organizer
- **Ruff**: Fast Python linter
- **mypy**: Static type checker
- **Bandit**: Security vulnerability scanner

## Local Development Setup

### 1. Install Development Dependencies

```bash
pip install -r requirements-dev.txt
```

### 2. Set Up Pre-Commit Hooks (Optional but Recommended)

Pre-commit hooks automatically check your code before each commit:

```bash
# Install pre-commit hooks
pre-commit install

# Run manually on all files
pre-commit run --all-files
```

## Manual Code Quality Checks

Before pushing your code, run these commands:

### Format Code with Black

```bash
# Check formatting
black --check .

# Auto-format files
black .
```

### Sort Imports with isort

```bash
# Check import sorting
isort --check-only .

# Auto-sort imports
isort .
```

### Lint with Ruff

```bash
# Check for linting issues
ruff check .

# Auto-fix linting issues
ruff check --fix .
```

### Type Check with mypy

```bash
mypy --install-types --non-interactive --ignore-missing-imports .
```

### Security Check with Bandit

```bash
bandit -r . -f screen
```

## Run All Checks at Once

```bash
# Format code
black .
isort .

# Run linting
ruff check --fix .

# Run type checking
mypy --ignore-missing-imports .

# Run security check
bandit -r .
```

## GitHub Actions

All pull requests and pushes to main/master/develop branches trigger automated checks:

### Checks Performed

1. **Formatting and Linting**
   - Black code formatting
   - isort import sorting
   - Ruff linting

2. **Type Checking**
   - mypy static type analysis

3. **Security**
   - Bandit security vulnerability scanning
   - Safety dependency vulnerability checking

### Viewing Results

- Check the "Actions" tab in GitHub to see workflow results
- Failed checks will block PR merges
- Click on failed workflows to see detailed error messages

## Common Issues

### Black Formatting Failures

```bash
# Auto-fix all formatting issues
black .
```

### Import Sorting Issues

```bash
# Auto-fix import sorting
isort .
```

### Ruff Linting Errors

```bash
# See what can be auto-fixed
ruff check --fix .

# Manual fixes required for remaining issues
```

## Configuration Files

- **pyproject.toml**: Configuration for Black, isort, Ruff, and mypy
- **.pre-commit-config.yaml**: Pre-commit hooks configuration
- **.github/workflows/code-quality.yml**: GitHub Actions workflow

## Code Style Guidelines

- Maximum line length: 120 characters
- Use type hints where possible
- Follow PEP 8 style guide
- Use meaningful variable names
- Add docstrings to functions
- Avoid print statements (use logging instead)

## Questions?

Open an issue if you have questions about code quality requirements or contributing.

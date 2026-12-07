.PHONY: setup synthetic bronze transform dashboard test demo all clean

VENV := .venv
PY := $(VENV)/bin/python
DBT := $(VENV)/bin/dbt
DBT_ARGS := --project-dir dbt_project --profiles-dir dbt_project

setup:
	python3 -m venv $(VENV)
	$(VENV)/bin/pip install --upgrade pip
	$(VENV)/bin/pip install -r requirements.txt

synthetic:
	$(PY) scripts/generate_synthetic.py

bronze:
	$(PY) scripts/ingest_bronze.py

transform:
	$(DBT) build $(DBT_ARGS)

dashboard:
	$(VENV)/bin/streamlit run dashboard/app.py

test:
	$(VENV)/bin/pytest -q

# end-to-end with synthetic data
demo: synthetic bronze transform

# end-to-end with the real Olist CSVs already placed in data/raw/
all: bronze transform

clean:
	rm -rf data/bronze/* data/warehouse.duckdb data/warehouse.duckdb.wal dbt_project/target dbt_project/logs

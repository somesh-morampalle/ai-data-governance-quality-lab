export PYTHONPATH := src

.PHONY: data test gate-ok gate-bad demo
data:      ; python data/generate.py
test: data ; pytest -q
gate-ok:   ; python -m dqlab.gate --data data/customers_serving_ok.csv  --reference data/customers_train.csv --contract contracts/customers.yaml --out-dir reports/ok
gate-bad:  ; python -m dqlab.gate --data data/customers_serving_bad.csv --reference data/customers_train.csv --contract contracts/customers.yaml --out-dir reports/bad
demo: data gate-ok
	-$(MAKE) gate-bad

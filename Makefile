.PHONY: setup run eval test sweep dataset
setup:   ; ./setup.sh
run:     ; python run_integrity_check.py --input_dir ./sample_submissions --output_dir ./reports
eval:    ; python evaluate.py
test:    ; python -m pytest -q tests
sweep:   ; python scripts/threshold_sweep.py
dataset: ; python scripts/build_sample_dataset.py

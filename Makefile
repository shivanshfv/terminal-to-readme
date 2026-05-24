.PHONY: install run clean help

help:
	@echo "Targets:"
	@echo "  make install   Install Python dependencies"
	@echo "  make run       Start the Streamlit app on http://localhost:8503"
	@echo "  make clean     Remove caches"

install:
	python3 -m pip install --user -r requirements.txt

run:
	bash run.sh

clean:
	find . -type d -name __pycache__ -prune -exec rm -rf {} +
	find . -type f -name "*.pyc" -delete

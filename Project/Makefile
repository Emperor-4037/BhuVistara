.PHONY: mock test seed
mock:
	npx @stoplight/prism-cli mock ../api_contract.yaml -p 4010
test:
	python -m pytest -q
seed:
	python -m pipelines.seed

PYTHON ?= python3
SDK ?= reference
PORT ?= 8731
LANGUAGES := ruby python go java node php dotnet
.PHONY: test contract-check conformance app docs docs-all verify verify-all parallel-test
test:
	$(PYTHON) -m unittest discover -s tests -v
contract-check:
	$(PYTHON) -m unittest discover -s tests -p test_contract.py
conformance:
	$(PYTHON) -m conformance.runner --sdk $(SDK)
app:
	$(PYTHON) -m playground --sdk $(SDK) --port $(PORT)
docs:
	$(PYTHON) -m docgen --sdk $(SDK)
docs-all:
	$(PYTHON) -m docgen --sdk all
verify: contract-check conformance docs app-test
verify-all: test
	@set -e; for sdk in $(LANGUAGES); do $(MAKE) verify SDK=$$sdk; done
parallel-test:
	$(PYTHON) -m unittest discover -s tests -p parallel.py
.PHONY: app-test
app-test:
	SENDER_TEST_SDK=$(SDK) $(PYTHON) -m unittest discover -s tests -p native.py

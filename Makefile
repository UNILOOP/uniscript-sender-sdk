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
verify-all: test parity-test docs-all
	@set -e; for sdk in $(LANGUAGES); do $(MAKE) app-test SDK=$$sdk; done
.PHONY: parity-test docs-archive
parity-test:
	SENDER_COMPARE_NATIVE=1 $(PYTHON) -m unittest discover -s tests -p parallel.py -v
docs-archive: docs-all
	cd build/docs && $(PYTHON) -m zipfile -c ../sender-docs.zip index.html reference $(LANGUAGES)
parallel-test:
	$(PYTHON) -m unittest discover -s tests -p parallel.py
.PHONY: app-test
app-test:
	SENDER_TEST_SDK=$(SDK) $(PYTHON) -m unittest discover -s tests -p native.py

.PHONY: native native-all $(addprefix native-,$(LANGUAGES))
native: native-$(SDK)
	$(MAKE) verify SDK=$(SDK)
native-all: $(addprefix native-,$(LANGUAGES))
	$(MAKE) verify-all
native-go:
	cd sdks/go && go test ./... && go vet ./... && go build -buildvcs=false -o .bin/driver ./cmd/driver
native-java:
	sdks/java/test --native-only
native-dotnet:
	sdks/dotnet/build
native-node:
	cd sdks/node && npm ci && npm test
native-python:
	PYTHONPATH=sdks/python $(PYTHON) -m unittest discover -s sdks/python/tests -v
native-php:
	composer --working-dir=sdks/php install --no-interaction
	composer --working-dir=sdks/php test
	$(PYTHON) -m sdks.php.tests.examples
native-ruby:
	ruby -Isdks/ruby/lib sdks/ruby/test/sdk_test.rb

.PHONY: packages
packages: native-all
	mkdir -p build/packages
	cd sdks/ruby && gem build uniscript-sender.gemspec --output ../../build/packages/uniscript-sender.gem
	$(PYTHON) -m pip wheel --no-deps ./sdks/python -w build/packages
	cd sdks/go && tar --exclude='*_test.go' -czf ../../build/packages/uniscript-sender-go.tar.gz go.mod *.go README.md examples
	cp sdks/java/target/uniscript-sender-*.jar sdks/dotnet/artifacts/*.nupkg build/packages/
	cd sdks/node && npm pack --pack-destination ../../build/packages
	composer --working-dir=sdks/php archive --format=zip --dir=../../build/packages --file=uniscript-sender-php

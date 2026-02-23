.PHONY: fmt validate upgrade-networking-v2

ENVS := $(wildcard envs/*)

fmt:
	terraform fmt -recursive

validate:
	@echo "==> Running module source validation..."
	python3 tools/validate_module_sources.py
	@for env in $(ENVS); do \
		echo "==> Validating $$env ..."; \
		terraform fmt -check $$env || exit 1; \
		rm -rf $$env/.terraform $$env/.terraform.lock.hcl; \
		terraform -chdir=$$env init -backend=false -input=false || exit 1; \
		terraform -chdir=$$env validate || exit 1; \
		echo "==> $$env OK"; \
	done
	@echo "==> All environments validated successfully."

upgrade-networking-v2:
	@echo "==> Upgrading networking module from v1 to v2 ..."
	@for env in $(ENVS); do \
		sed -i'' -e 's|/versions/v1|/versions/v2|g' $$env/main.tf; \
		sed -i'' -e 's|"v1"|"v2"|g' $$env/module-lock.json; \
	done
	@echo "==> Done. Run 'make validate' to see the breaking change."

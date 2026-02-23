# payments-api-infra

Application infrastructure repo for the **Payments API**, consuming the shared
`tf-mod-networking` Terraform module via relative filesystem paths with versioned
directories (`versions/v1`, `versions/v2`).

## Prerequisites

| Tool | Version |
|------|---------|
| Terraform | >= 1.0.0 |
| Python | >= 3.8 |
| GNU Make | any |

## Repository layout

```
payments-api-infra/
├── Makefile
├── azure-pipelines.yml
├── tools/
│   └── validate_module_sources.py
└── envs/
    ├── dev/
    │   ├── main.tf
    │   ├── versions.tf
    │   └── module-lock.json
    └── prod/
        ├── main.tf
        ├── versions.tf
        └── module-lock.json
```

## Environments

| Environment | Address Space | Subnet Count | Module Ref |
|-------------|--------------|--------------|------------|
| dev | 10.10.0.0/16 | 2 | v1 |
| prod | 10.20.0.0/16 | 2 | v1 |

## Running validation

```bash
# Format check + terraform validate for all envs
make validate

# Format only
make fmt
```

The `make validate` target will:
1. Run `tools/validate_module_sources.py` to check module names, source refs,
   and lock-file consistency.
2. Run `terraform fmt -check` on each environment.
3. Run `terraform init -backend=false` and `terraform validate` on each
   environment.

## Simulating a module upgrade (v1 → v2)

### 1. Bump the ref automatically

```bash
make upgrade-networking-v2
```

This updates the module source path from `versions/v1` to `versions/v2` in both
`envs/*/main.tf` and `envs/*/module-lock.json`.

### 2. Observe the breaking change

```bash
make validate
```

`terraform validate` will **fail** because `versions/v2` of the networking module
renamed the output `subnet_ids` → `private_subnet_ids`.

### 3. Fix the breaking change

In each environment's `main.tf`, update the reference:

```hcl
# Before (v1)
value = module.networking.subnet_ids

# After (v2)
value = module.networking.private_subnet_ids
```

Then re-run `make validate` — it should pass.

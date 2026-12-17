### 1.5.0 (Next)
- Add `goss_add` and `goss_autoadd` plugin modules.
- Add `terraform_output` plugin module.

### 1.4.4
- Add new parameters for `packer` plugin modules.
- Add new parameters for `terraform` plugin modules.
- Fix `terraform_import` during `check` mode.

### 1.4.3
- Prevent import to existing state address in `terraform_import` module.
- Validate `faas` function existence in `remove` module.
- Add `log_level` parameter to `goss` modules.
- Fix path parameter defaults for `goss`, `packer`, and `terraform` modules.

### 1.4.2
- Add new parameters for remaining `faas` plugin modules.
- Update `import` pattern to new Ansible collection structure.

### 1.4.1
- Add new parameters for `puppet` plugin modules.
- Add new parameters for first half of `faas` plugin modules.
- Use `str` from `Path` type conversion in params converter for modern Ansible JSON serialization.

### 1.4.0
- Finish adding OpenFaaS modules.
- Deprecate `replace` and `update` params for `faas_deploy`.

### 1.3.2
- Miscellaneous minor Terraform module plugin fixes.
- Minor documentation corrections.
- Update GoSS `format`, Packer `on_error`, and Puppet `server_port` validations.
- Add `choices` specification where appropriate.

### 1.3.1
- Improve accuracy of `default` in plugin documentation.
- Improve check on boolean parameters with default `true`.
- Add `strategy` parameter to `faas_deploy` module.
- Further define `list` type parameters with `elements` specifications.

### 1.3.0
- Simplify `var` parameter in Hashi modules to dictionary type.
- Minor code improvements and fixes.
- Increase minimum GoSS version to 0.4.0.
- Add first set of OpenFaaS modules.

### 1.2.1
- General code improvements.
- Improve `changed` detection for `terraform_fmt` module.
- Add `replace` parameter to `terraform_apply` module.
- Add `diff` and `write` parameters to `packer_fmt` module.
- Fix `vars` parameter in `goss` modules.
- Fix complex type variable inputs for `terraform` and `packer` modules.

### 1.2.0
- Finish adding Terraform modules.

### 1.1.1
- Various plugin module code stability improvements and fixes.

### 1.1.0
- Add first set of Terraform modules.

### 1.0.2
- Improve parameter validation.

### 1.0.1
- Essentially 1.0.0 re-release with updated documentation.

### 1.0.0
- Initial release.

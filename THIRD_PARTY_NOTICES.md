# Third-party notices

Aegis Ledger's original code is licensed under [Apache-2.0](LICENSE).
This notice does not relicense third-party material. The respective
copyright holders retain their rights, and the applicable upstream
license terms and notices take precedence for each third-party component.

## Materials included in the source repository

| Repository path | Upstream material | License information |
| --- | --- | --- |
| `security/schemas/cyclonedx/bom-1.7.schema.json` | [OWASP CycloneDX 1.7 JSON schema](https://github.com/CycloneDX/specification) | Apache-2.0, declared by the file. Copyright (c) OWASP Foundation. |
| `security/schemas/cyclonedx/spdx.schema.json` | [SPDX enumeration schema as distributed by CycloneDX](https://github.com/CycloneDX/specification) (file comment: v1.1-3.29.0) | CycloneDX distributes its schemas under Apache-2.0; preserve upstream notices and verify version-specific notices for this schema. |
| `security/schemas/cyclonedx/jsf-0.82.schema.json` | JSON Signature Format (JSF) schema as distributed by CycloneDX | Apache-2.0, declared by the file. JSF was developed by Anders Rundgren in the OpenKeyStore project. |

The included schema files retain their upstream content. See [NOTICE](NOTICE)
and the [CycloneDX specification](https://github.com/CycloneDX/specification)
for the upstream attribution and license information.

## Runtime and development dependencies

Dependencies installed from [poetry.lock](poetry.lock) are separate third-party
works. Their own license texts, copyright notices, and any applicable source
distribution requirements remain in effect. The declared project license is
not a license for all contents of a container image.

The Delivery image includes the Python interpreter, Debian packages and
Python libraries. PostgreSQL, Redis and pgAdmin are separately obtained
images when running the development Compose configuration; they are not
bundled application services inside the Aegis Ledger Delivery image.

Particular attention is required for dynamically linked or bundled native
libraries (including those inside psycopg2-binary), the MPL-licensed certifi
certificate bundle, and GPL/LGPL-covered Debian packages. A component list or
an SPDX label alone does not establish that distribution obligations have
been fulfilled.

## Finding version-specific license information

For images built from this repository, consult the SBOM for the precise
image digest and platform and the notices actually shipped by each component:

- Debian copyright and license information: `/usr/share/doc/<package>/copyright`
  and `/usr/share/common-licenses/`.
- Python package metadata: `*.dist-info/METADATA` and the original license
  and notice files under the installed distribution directories (the Delivery
  environment is `/opt/venv`).
- The Python interpreter's upstream license and applicable native-library
  notices; inspect the actual interpreter and bundled libraries.
- Any exact-version corresponding source and additional notices required by
  the applicable upstream terms must accompany or be made available with
  the distribution as those terms require.

The [Debian copyright policy](https://www.debian.org/doc/debian-policy/ch-docs),
[Psycopg license information](https://www.psycopg.org/docs/license.html),
[certifi license](https://github.com/certifi/python-certifi/blob/master/LICENSE)
and [Python licensing information](https://docs.python.org/3/license.html)
are useful starting points for this review. Consult the specific installed
versions rather than relying on the current upstream documentation alone.

## Release review

Before distributing any image outside the private repository, the maintainer
must review the version-specific license texts and notices, resolve missing
or conflicting scanner results, and arrange delivery of corresponding source
where required by third-party licenses. Retain the review evidence by digest
for both AMD64 and ARM64. This document is an attribution and review guide,
not a claim that all third-party distribution obligations have been satisfied.

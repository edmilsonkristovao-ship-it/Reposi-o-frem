# Publishing to PyPI

The manual GitHub Actions workflow builds and validates the package before
uploading using PyPI Trusted Publishing (OIDC). It does not publish on a push.

The prospective package name is `rigor-framework`; check availability
before registering a pending publisher. If it is already taken, choose a
distinct available name and update `pyproject.toml`, documentation and the
publisher configuration consistently.

1. Sign in to PyPI and enable two-factor authentication.
2. Open https://pypi.org/manage/account/publishing/ and add a pending GitHub publisher.
3. Enter:
   - PyPI project name: rigor-framework
   - Owner: edmilsonkristovao-ship-it
   - Repository: Reposi-o-frem
   - Workflow name: publish.yml
   - Environment: pypi
4. In GitHub, configure the pypi environment with appropriate protection where applicable.
5. On the repository's Actions page, choose Publish to PyPI, Run workflow,
   and select main. Review the package version and job output.
6. Verify the resulting PyPI project, package metadata and installation in a clean environment.

No API token should be committed or shared in chat. Adding a pending publisher
does not reserve a project name. The package is not released to PyPI until the
workflow completes successfully.

Official reference:
https://docs.pypi.org/trusted-publishers/creating-a-project-through-oidc/

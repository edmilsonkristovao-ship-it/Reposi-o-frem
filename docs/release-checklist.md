# Release checklist

Before publication:
- Confirm author identity, distribution rights and proposed MIT license.
- Check repository and PyPI distribution name availability.
- Review every file for accidental confidential data.
- Run GitHub Actions on Windows and Linux.
- Configure a private security contact.
- Create a version tag and a GitHub Release only when checks pass.

Publishing:
1. Create a GitHub repository (private while reviewing).
2. Upload the contents of this archive, including hidden .github and .gitignore.
3. Review the first commit and test workflow, then make the repository public.
4. Configure PyPI trusted publishing before releasing a package. Do not publish
   using a name that already belongs to someone else.
5. Collect genuine feedback, usage and contributions. Never invent metrics.
6. If applying to the Claude for Open Source program, disclose the project's
   actual maturity and use genuine URLs and evidence.

The source repository is separate from PyPI publication, GitHub releases and support-program applications; verify each separately.

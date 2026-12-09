# Updating GitHub

The local repository uses branch `main` and this SSH remote:
`git@github.com:vriddhigoenka/ML_Duke_Course_Compass.git`.

For future updates, run these commands from the project root:

```sh
git status --short
git add .
git diff --cached --stat
git commit -m "Update Course Compass"
git push origin main
```

Inspect the staged file list before committing. `.gitignore` excludes credentials,
the virtual environment, downloaded encoder weights, local feedback, personal
assessment files and generated output. It retains the small original model
artifacts and legacy evidence files required by the preservation checks.

If SSH authentication fails, register this computer's public SSH key with the
GitHub account that has access to the repository. Keep private keys local.

Duke academic sources and pretrained weights retain their original ownership;
no redistribution license was supplied for the academic snapshots. Preserve
source and model attribution when changing repository visibility or licensing.

Before final submission, add the actual repository and recording URLs to your
submission materials and `videos/README.md`. New supervised rebuild training
still requires real labels; original experiment results remain separate.

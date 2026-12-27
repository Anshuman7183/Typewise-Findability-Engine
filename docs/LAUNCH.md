# Launch steps

The launch is step E of [the plan](PLAN.md), after the live checker, the brand report, all 20 questions and the fix test. Nothing is merged, renamed or published until the owner says so.

**The live checker needs its own free host.** GitHub Pages can show only the page. Without a host the page says the checker is not available, and the study still works. What to change: the end of [CHECKER.md](CHECKER.md).

None of these steps has been done. Do them in this order, and stop if one fails.

**Before you start**
- The run is finished, or you are happy to publish a part-finished one. The page shows how many questions are checked.
- `site/data.json` and `site/brands.json` are built, committed and pushed on the `sifarish` branch.
- Both checks pass:

```powershell
.venv\Scripts\python -m sifarish.validate
.venv\Scripts\python -m sifarish.build_site --check
```

## 1. Merge

On GitHub, open a pull request from `sifarish` to `main`, read it, and choose **Create a merge commit**. That keeps every commit and makes the step easy to undo.

- **What it breaks:** probably nothing, but check the Typewise dashboard. Streamlit runs `app.py` from `main` and updates itself after a merge. `app.py` is now a small launcher for `case-studies/typewise/app.py`. Open the [dashboard](https://typewise-findability-engine-x5ktxxemynmcpa5ds4tg6l.streamlit.app/) a few minutes later. Links to old Typewise file paths on `main` (for example `/blob/main/research/...`) stop working, because those files moved.
- **Undo:** press **Revert** on the merged pull request and merge the revert. The branch and its history stay. To merge the work again later, first revert the revert.

## 2. Rename the repository

Streamlit finds an app by its repository name. [Its guide](https://docs.streamlit.io/deploy/streamlit-community-cloud/manage-your-app/rename-your-app) says to delete the app **before** a rename, or you can lose control of it. So this step starts on Streamlit and step 5 finishes there.

1. On [share.streamlit.io](https://share.streamlit.io), open the app's **Settings**. Write down its address, its Python version and any secrets.
2. Delete the app. This removes only the running copy. The code stays on GitHub.
3. On GitHub: **Settings > General > Repository name**, type `sifarish`, press **Rename**.
4. On your computer:

```powershell
cd "d:\projects\Typewise Findability Engine"
git remote set-url origin https://github.com/Anshuman7183/sifarish.git
git switch main
git pull
git switch -c rename-links
```

5. Change `REPO_URL` in `sifarish/settings.py` to the new address. Build the data file again, because it holds that link: `.venv\Scripts\python -m sifarish.build_site --run 2026-W52-main`. Commit, push the branch, and merge it with a pull request.

- **What it breaks:** the dashboard is offline from the delete until step 5. GitHub sends old repository links and `git` addresses to the new name, but only while no new repository uses the old name.
- **Undo:** rename it back on the same page, set the old address with `git remote set-url`, undo the `REPO_URL` change, and deploy the dashboard again as in step 5 with the old name.

## 3. Turn on Pages

On GitHub: **Settings > Pages > Build and deployment > Source: GitHub Actions**. Do not choose a branch, because that would publish the whole repository.

- **What it breaks:** nothing. No page exists until step 4. Your own site at `anshuman7183.github.io` is a different repository and does not change.
- **Undo:** nothing is published yet, so you can leave the setting as it is.

## 4. First publish

On GitHub: **Actions > Publish the site > Run workflow**, branch `main`. The button appears only after step 1, because GitHub looks for it on `main`.

The workflow runs `validate`, then `build_site --check`, and stops if `site/data.json` or `site/brands.json` is missing, holds sample data, or does not match the saved answers and checks. Then it publishes the `site` folder. The sample data is in `tests/`, so it is never published.

Then open https://anshuman7183.github.io/sifarish/ on a computer and a phone. Share the link in a private chat to see its picture.

- **What it breaks:** nothing that existed. From now on the results are public on a web page. Search engines and other sites may keep a copy, even after you take it down.
- **Undo:** **Settings > Pages**, open the menu next to "Your site is live", choose **Unpublish site**. To go back to an older version instead, revert the change on `main` and run the workflow again.
- **To update the site later:** build, commit, merge to `main`, and run the workflow again. It never runs by itself.

## 5. Put the Typewise dashboard back

On [share.streamlit.io](https://share.streamlit.io), press **Create app** and choose:

| Field | Value |
| --- | --- |
| Repository | `Anshuman7183/sifarish` |
| Branch | `main` |
| Main file path | `app.py` |
| App URL | the address from step 2, without `.streamlit.app` |
| Advanced settings | the same Python version and secrets as before |

Streamlit says an address is normally free again right after its app is deleted. If you get the same one, every old link works again.

- **What it breaks:** if the old address is refused, old links to the dashboard stay broken. Then change the link in `README.md` and in the **Website** field on the GitHub page. Leave the frozen Typewise files as they are.
- **Undo:** delete the new app. To return to the old setup, undo step 2 as well.

## After the launch

- Set the **Website** field on the GitHub page to the new site.
- Change "Not published yet" in `README.md`, `CLAUDE.md` and `docs/PLAN.md`.

## Decisions to make first

1. **When to publish:** now, with part of the questions checked, or after the whole run.
2. **Dashboard downtime:** the dashboard is offline between steps 2 and 5. Doing steps 2 to 5 in one sitting keeps that short.
3. **Its address:** keep the long Typewise address, so old links work, or choose a shorter one and update the links.

## Sources, read on 26 December 2026

- Streamlit: [renaming](https://docs.streamlit.io/deploy/streamlit-community-cloud/manage-your-app/rename-your-app), [deleting](https://docs.streamlit.io/deploy/streamlit-community-cloud/manage-your-app/delete-your-app)
- GitHub: [renaming a repository](https://docs.github.com/en/repositories/creating-and-managing-repositories/renaming-a-repository), [Pages source](https://docs.github.com/en/pages/getting-started-with-github-pages/configuring-a-publishing-source-for-your-github-pages-site), [unpublishing](https://docs.github.com/en/pages/getting-started-with-github-pages/unpublishing-a-github-pages-site)

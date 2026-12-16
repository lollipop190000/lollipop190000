# Profile setup

The README and assets are ready to display. To publish, place the contents of this folder at the root of the public repository `lollipop190000/lollipop190000`. Include the hidden `.github` directory and the `scripts` directory for updates.

## Refresh the records

The included snapshot works offline. After publication, the **Refresh profile activity** workflow runs daily at 00:17 Korea time (15:17 UTC on the preceding day). GitHub may delay scheduled runs. GitHub Actions needs permission to commit to the default branch. To check it, select **Actions → Refresh profile activity → Run workflow** on the default branch. No personal access token or separate hosting is required.

With Python 3.10 or later, run `python3 scripts/update_profile.py` from the repository root to refresh the four statistics SVGs locally. If the calendar format changes or a request fails, the script exits before replacing the snapshot.

## What the cards measure

- The calendar matches the contribution history visible to a signed-out visitor on GitHub. Counts include all contribution types GitHub displays. They can include anonymized activity if enabled in the account settings.
- Active days have at least one contribution. The longest streak counts consecutive active days within the displayed calendar. Tied best days use the earliest date.
- Repo and star counts cover public, non-fork repositories owned by this account, including the profile repository after publication.
- Language percentages use the GitHub Languages API and aggregate code bytes across those repositories, excluding the profile itself. The four largest languages are shown separately. All others are grouped as Other.
- The avatar, selected projects, commit references and stack are curated and stay fixed when statistics refresh.

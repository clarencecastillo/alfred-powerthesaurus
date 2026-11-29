# Power Thesaurus Search for Alfred #

> **Retired (Nov 2026).** Power Thesaurus now answers non-browser clients with a Cloudflare bot check (HTTP 403), so this workflow can no longer fetch results. The 403 was seen from two different Macs and on Alfred 6, and it comes from the site, not from the workflow. Getting past a bot check is not something this project will do, so it is no longer maintained.
>
> The Python 3 / Alfred 5 port on this branch works against a stand-in API and is kept for reference (the tests pass); it just has nothing to talk to. If you need a thesaurus in Alfred, look for another workflow in the Alfred gallery, or build on a source that allows scripts, such as the free [Datamuse API](https://www.datamuse.com/api/) (`rel_syn` / `rel_ant`).

Search for synonyms and antonyms on [Power Thesaurus](https://www.powerthesaurus.org) from [Alfred 5](https://www.alfredapp.com/).

![](demo.gif "")

## Installation ##

Requirements:
- [Alfred 5](https://www.alfredapp.com/) with the Powerpack
- Python 3 at `/usr/bin/python3`. macOS no longer ships Python 2, and `/usr/bin/python3` comes with the Xcode Command Line Tools (macOS offers to install them the first time the workflow runs, or run `xcode-select --install`). Nothing else needs installing.

Download the latest `PowerThesaurus-x.x.x.alfredworkflow` from [GitHub](https://github.com/clarencecastillo/alfred-powerthesaurus/releases) and open it to import it into Alfred.

The workflow checks GitHub for a newer release once a day and shows an "Update available" entry on top of the results; press `⌘+↩` on it to open the download page.

## Usage ##

Primary commands:
- `pows <word>` — Search Power Thesaurus for synonyms of `<word>`.
- `powa <word>` — Search Power Thesaurus for antonyms of `<word>`.

For both primary commands:
  - `↩` or ` ⌘+C` — Copy highlighted entry to the clipboard
  - `⌘+L` — Show full query in Alfred's Large Text window
  - `⌘+↩` — Open highlighted entry in browser
  - `SHIFT` — Preview highlighted entry's page using quicklook

## Results ##

Resulting synonyms or antonyms will be sequentially listed according to user rating.

## Development ##

There is nothing to install for the workflow itself: it uses only the Python standard library. To run the tests:

```sh
/usr/bin/python3 -m venv .venv
.venv/bin/pip install pytest
.venv/bin/pytest
```

The tests replay recorded API answers; `tests/test_live.py` makes one real request and is skipped when the API is unreachable. See [AGENTS.md](AGENTS.md) for the layout and how to try the script filter by hand.

## Troubleshooting ##

#### SSL Errors
If you're having SSL issues, try temporarily disabling it by setting the workflow environment variable `ALFRED_PT_SSL_VERIFICATION` to `False`. This will bypass SSL verification as a workaround while waiting for the SSL certificate to be rectified. You can check Power Thesaurus's SSL certificate status [here](https://www.sslshopper.com/ssl-checker.html#hostname=api.powerthesaurus.org). Be sure to set it back to `True` when all's green.

#### Other Errors
For other errors, please open an issue describing how you got the error and together with the logs from `Alfred > Workflows > Debugging Mode` if possible. Errors from the API (for example its firewall refusing a request) are shown as an entry in the result list.


## Related Links ##

[GitHub Repository](https://github.com/clarencecastillo/alfred-powerthesaurus)
[Alfred Forums](https://www.alfredforum.com/topic/10576-powerthesaurus-search/)
[Packal](http://www.packal.org/workflow/powerthesaurus-search)

## Releases ##

1. Bump the version in `src/version`, `metadata.json` and the top-level `version` key of `src/info.plist` (a test checks they agree).
2. Run `scripts/build.sh` to create `PowerThesaurus-x.x.x.alfredworkflow` and commit it in place of the old one.
3. Publish it as a GitHub release tagged `vx.x.x` (the update check reads the latest release tag).

## Licensing ##

This workflow is released under the [MIT Licence](http://opensource.org/licenses/MIT).

By using this workflow, you acknowledge, understand and signify your agreement to Power Thesaurus Website's [terms and conditions](https://www.powerthesaurus.org/_terms_conditions), and [privacy statement](https://www.powerthesaurus.org/_privacy_statement).

## Acknowledgements ##

Big shoutout to the heroes that made Power Thesaurus possible. Help keep the platform free for everyone by [giving your support](https://www.powerthesaurus.org/_about).

It is heavily based on [deanishe's](https://github.com/deanishe) [Alfred-Workflow](http://www.deanishe.net/alfred-workflow/), also
[MIT-licensed](http://opensource.org/licenses/MIT).

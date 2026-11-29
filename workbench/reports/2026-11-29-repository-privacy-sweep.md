# Repository privacy sweep — 29 November 2026

Read-only check for batch 25 item 145. This report gives locations only; it does
not repeat the identifying text. The repository and pull requests are public.

## Findings, worst first

| Severity | What | Where | Suggested change |
|---|---|---|---|
| Important | A possible personal name, matching the public account handle's first-name-like prefix, appears as ordinary prose in a pull request body. The person's identity is unverified. | PR #220, body line 1 | Check the identity privately; if it identifies User 1 or User 2, edit the public PR description to use “User 1” or “User 2”. A new workbench commit cannot change existing PR prose. |
| Important | The same possible personal name appears in reachable commit messages, outside account handles and URLs. | Commit-message locations below | Check the identity privately and decide whether public history needs remediation. Do not rewrite public history casually; a new commit will not remove old messages. Use “User 1” and “User 2” in future messages. |

### Commit-message locations

Each reference is `short commit hash:message line`. The identifying text is
deliberately omitted.

`77be54105d:1`, `a46337a394:3`, `46f6f81df5:1`,
`378c39b772:3`, `e9d2bd582c:1`, `93bd0bce20:3`,
`7c96a83af5:1`, `112e64f02f:3`, `ca16ae39b2:1`,
`6b01f3c590:1`, `d7448b6741:1`, `56aed78ad5:3`,
`24b949d825:7–8`, `bebc56d531:1`, `f88e882393:1`,
`fb34bea5b6:3,6`, `5c5f6a2ca6:1`, `e188229c00:3`,
`ab092225f9:1`, `8cac37cdb1:3`, `05b4eb5182:1`,
`4025673015:3`, `c777a994d6:3`, `a64e213178:3,7`,
`3d9945bf8e:3`, `19c96754d2:3`, `e80902b659:6`,
`897fbd75a6:3,11`.

## Coverage and limits

- Checked 1,207 tracked files at `bfe6087`: 1,007 readable UTF-8 text files
  and 200 images. All 200 images had metadata inspection and OCR; 13 large
  images needed a scaled OCR pass. No image yielded a candidate personal name,
  home path or non-example email. OCR can miss small or stylized text.
- Checked 808 commit messages reachable from local refs and all 266 readable pull request
  titles and bodies. PR review bodies and the readable issue comment were also
  searched. Deleted or unreachable history and inaccessible attachments were
  outside this check.
- No current tracked file had that standalone name candidate. No
  non-reserved email address was found in readable current text or image OCR.
  The other apparent PR name matches were the public repository handle in URLs;
  commit author and co-author metadata was treated as public account metadata.
- Home-directory pattern matches in `tests/test_data_location.py:17–18,24`
  are synthetic test fixtures. Regional names in public country-source research and
  example households do not establish a private household location.
- Neither person's legal name nor private home region was supplied to this
  audit. The sweep used the public handle's name-like prefix, personal-path patterns, email
  patterns, metadata and visual text; it cannot prove an unknown name or place
  is absent.

This audit changed no shipped file, public PR description or Git history.

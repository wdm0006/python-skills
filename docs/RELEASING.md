# Maintaining Dev Skills releases

Review changes monthly. Cut a release when there is a coherent set of
user-visible improvements, or sooner for a necessary correction. Skip an
empty release. This is a maintainer checklist, with no scheduled publishing.

1. Compare main with the last published tag. Check install ID changes,
   command prerequisites and contributor credit. Document upgrade impact.
2. Set the marketplace metadata version and add the same version to
   [the changelog](../CHANGELOG.md). Use a minor release for compatible
   new skills and a patch for corrections. Call out removed or renamed
   install IDs before a breaking release.
3. Regenerate with `python3 tools/catalog.py`. Check the generated files,
   run the [contributor checks](../CONTRIBUTING.md) and verify the
   installed inventory with `python3 tools/catalog.py --check --install`.
   Check a current skills CLI command in a disposable project too.
4. After review, check the merged SHA, both workflow results and existing
   tags. Publish only when authorized. Target that exact SHA with a GitHub
   release. Use tag-specific links for examples. Verify the tag resolves
   to the reviewed SHA and check the rendered notes.
5. Keep published tags stable. For a regression, document the impact, ship
   a corrective version and point affected users to the previous working tag.

The [social preview](social-preview.png) comes from [this SVG](social-preview.svg)
at 1280 × 640. Update the image in GitHub repository settings when branding
changes. The [skills.sh directory configuration](https://skills.sh/docs/customize)
in `skills.sh.json` is generated from the catalog. [Directory updates](https://skills.sh/docs/faq)
are independent of releases.

# Identity and defaults

Edit `ui/src/config/brand.ts` for VONA AI, the tagline, market defaults, asset paths, integrations and the private GitHub URL. Set the repository link flag to false for customer deployments. Unknown contact, documentation, website and social destinations stay empty. Do not point technical provider links to the product repository.

- The nested V suggests a reply within a voice signal. The provisional vectors in `ui/public/brand` include light, dark, monochrome and compact variants. No trademark clearance is implied.
- From `ui` with locked dependencies installed run `node scripts/render-brand.mjs` to regenerate the 512 px app icon, favicon and 1200 × 630 social preview.
- Theme tokens live in `ui/src/app/globals.css`. Check both modes, keyboard focus, mobile and Thai glyphs after token changes. API identity is in `api/app.py`. The embed global, endpoint paths and generated API client remain compatible.
- English admin UI, Thai-first starter prompt, English fallback, Thailand +66 and Asia/Bangkok for an unset preference. THB is reserved for future display with a conversion source. Existing prices and stored timestamps are unchanged.
- Overview examples are readable without a model call. They do not provision agents, contacts or external tools. Use Create Agent → Blank Canvas, paste a reviewed prompt and set permissions manually.
- The managed model provider, enterprise entitlements and external processing disclosures retain their real names. Hosted authentication templates are controlled by their provider. Review upstream technical documentation separately before publishing it as customer documentation.

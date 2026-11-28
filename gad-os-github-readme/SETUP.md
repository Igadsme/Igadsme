# Install GAD-OS

1. Create or open the public GitHub profile repository `Igadsme/Igadsme`.
2. Copy README.md, assets/, scripts/ and .github/ into the root. Keep the existing files you need. Commit to the default branch.
3. In Actions, run **Refresh contribution telemetry** manually. It also runs daily. If the default workflow token cannot query GraphQL, add a repository Actions secret named `PROFILE_TOKEN` with a personal access token that has access to your own contribution information. Never commit the token. Ensure Actions has permission to write repository contents.
4. Replace the LinkedIn search link with your exact profile URL and the email card destination with your actual contact URL or address. Verify the Andy-8 organization link points to the intended project.

The original concept's custom GitHub sidebar, background, navigation, profile picture and fictional stats cannot be reproduced through README Markdown. The hero is a raster illustration, project cards are individually linked images, and the 3D calendar is generated SVG, not an interactive WebGL scene. All main sections are designed for GitHub's normal README container. The first calendar render requires API access; no fake activity counts are included.

The optional `scripts/build_assets.py` reconstructs the visual crops from the source mockup using Pillow and DejaVu fonts. It is not needed for GitHub Actions.

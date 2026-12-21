# FygoNAS Translator — Brazilian Portuguese for FygoOS

[Português (Brasil)](README.md) | **English**

An independent community project that adds Brazilian Portuguese to the FygoOS web interface through a Python-based reverse proxy. The native web server, firmware, data, and original system files do not need to be modified.

**Translation:** v4.0.0-beta.4 · **Installer:** v1.2.1 experimental

## What's new in Beta 4

The Downloads app now includes 412 reviewed Brazilian Portuguese interface entries, covering tasks, download links, file selection, transfer settings, monitored folders and trackers. The proxy enables the translation only for the compatible application build.

On the second FygoNAS installation, the `--check-only` command, HTTP resources, and visual checks of the Downloads task list and all four settings tabs passed. Docker and the main translation remained active.

## What's new in Beta 3

- Brazilian Portuguese Docker interface (640 entries), including Compose, networks, images and containers.
- Brazilian Portuguese wording improvements for the recycle bin, deletion and restoration dialogs.
- Fygo TV (1,086 entries), Photos (1,417 entries) and Fygo Seek (3,913 entries), with dedicated proxy-served locale resources.
- The Photos desktop alias `trim.photos.main` now displays Fotos in Brazilian Portuguese.
- Installer v1.2.0 validates the six new dictionaries, compatible application builds and active HTTP resources.

The new dictionaries use local machine translation and translation memory, with manual review of the main menus and messages. This pre-release requires additional environment testing. Optional application patches are enabled only when the original files match the reference build. Missing or incompatible applications do not prevent the primary translation from working. Restart `fygo-ptbr` after installing a compatible application to detect its translation.

On the first visit through the translated port, applications inherit Brazilian Portuguese from the main interface when selected. Subsequent per-application language preferences are respected. The Photos language is client-side. External media metadata, AI results, Docker registry descriptions and backend responses may retain their original languages. Check active applications at `http://NAS_IP:5680/__fygo_ptbr_apps`.

Reference-build validation: installer `--check-only` and HTTP checks passed for all four optional applications after activation. The desktop displayed Fotos, the Photos home and recycle bin rendered in Brazilian Portuguese, and the Fygo TV sign-in screen rendered in Brazilian Portuguese. Authenticated Fygo TV flows, visual Fygo Seek flows and installation on a second NAS remain pending further testing.

## v4 history

In addition to the main interface and 19 localized desktop app identifiers, v4 translates the App Center category and source labels, eight official app display names, and descriptions for all 14 collected official apps. The user confirmed both the manual v4 proxy test on a separate port and the integrated update with installer v1.1.0 on the experimental NAS.

Community application brands and Fygo product names remain unchanged. Community descriptions, promotional banners with embedded text, and other uncovered areas may still appear in English. The previous v3 remains available through repository history and installed releases; this new release is experimental.

### Beta 2 release correction

The beta.1 tag was published against version 3 before the v4 files were committed to the main repository. Beta 2 corrects the release metadata so the new tag can point to the already tested v4 code. The proxy, installer and 16 dictionaries remain unchanged. To install this specific edition after the tag is published, choose `v4.0.0-beta.2` when prompted for the Git reference.

## Quick installation

> Use this experimental HTTP proxy only on a trusted local network. It does not provide its own HTTPS and must not be exposed directly to the Internet. Review the repository and the files you intend to run before executing third-party code.

1. Install and configure FygoOS normally.
2. Enable SSH and connect as a regular administrative account with `sudo` access.
3. Copy and paste the following block into your NAS terminal:

```bash
WORK=$(mktemp -d /tmp/fygo-install.XXXXXX) && \
git clone --depth 1 https://github.com/WesleyBarbosa1991/FygoNas-tradutor.git "$WORK" && \
bash "$WORK/install.sh" --repo https://github.com/WesleyBarbosa1991/FygoNas-tradutor.git
```

The installer asks for the NAS private IPv4 address, its original HTTP port (default **5666**), the translated interface port (default **5680**), a local service account, and the Git reference (default `HEAD`). Review the values, confirm that you trust the code source, and authorize installation. When required, `sudo` will prompt for your administrative password.

The installer prompts and logs are currently in Brazilian Portuguese. The installer asks for confirmation using `s` (yes).

**Do not run the installer as root or with `sudo bash`.** The installation step requests administrative privileges only when necessary. Argos, pip, and aiohttp are not required on the NAS.

When the installer displays `INSTALAÇÃO CONCLUÍDA` (installation complete), open the translated interface address printed in the terminal:

- Translated interface: `http://NAS_IP:5680/`
- Original interface: `http://NAS_IP:5666/`

Replace `NAS_IP` with the actual server address. If you selected different ports, use the values reported by the installer.

Press **Ctrl+F5** and, if needed, choose **Português (Brasil)** in your personal settings (My Account → Language & Time). The language preference is retained in the same browser and at the same address, including after logout/login and reboot, provided the site storage is preserved.

## Requirements and compatibility

- FygoOS with a compatible frontend (known reference build).
- Python 3, Git, Bash, systemd, and sudo.
- Private IPv4 local network, administrative SSH access, and HTTPS access to the repository.
- An available proxy port distinct from the original HTTP port.

The NAS tests used Python 3.11.2, Git 2.39.5, and Linux x86_64. The installer validates dependencies, data structures, and frontend hashes before activating the service. If it encounters an incompatible build, it aborts rather than forcing a patch. Compatibility with all FygoOS versions is not guaranteed.

## Check compatibility without installing

To check the build before making changes to system services or directories:

```bash
WORK=$(mktemp -d /tmp/fygo-check.XXXXXX) && \
git clone --depth 1 https://github.com/WesleyBarbosa1991/FygoNas-tradutor.git "$WORK" && \
bash "$WORK/install.sh" --repo https://github.com/WesleyBarbosa1991/FygoNas-tradutor.git --check-only
```

The `--check-only` mode downloads the components into a temporary directory, validates the 16 JSON files, checksums, and two original bundles, builds the 18 translated resources in memory, and checks catalog localization using local JSON fixtures. It does not start the proxy or modify the existing installation. Review the code before authorizing validation because it executes the Python scripts supplied by the repository.

## Update an existing installation

Run the **Quick installation** block again, retain your desired IP, account, and ports, and select the reference for the version you want to install. There is no need to uninstall the proxy first.

The installer stores releases under `/opt/fygo-ptbr-proxy/releases/`, switches the `current` symlink, records installation state, and saves a backup of the previous configuration in `/opt/fygo-ptbr-proxy/backups/`. If activation fails, it attempts to restore the previous installation. The translated interface may be briefly unavailable during the switch.

An update of **FygoOS itself** is different from a translator update. A new build may change the frontend and require new patches. In that case, use the original port and wait for a compatible version.

## Features and coverage

| Metric | Status |
|---|---|
| Localization files | 16 JSON files |
| Text entries processed | 6,824 |
| Entries differing from English | 6,486 |
| Translated native application identifiers (including Photos alias) | 20 |
| Docker, Downloads, Fygo TV, Photos and Fygo Seek entries | 7,468 |
| Static HTTP resources modified in memory | 18 (16 JSON + 2 JS bundles) |
| Read-only store JSON routes | 3 |
| Official store app display names translated | 8 |
| Official app descriptions translated | 14 |
| Persistent language preference | Browser (same origin) |
| Automatic startup | systemd service |

The translation covers the resources handled by this version. In the app store, only recognized presentation fields are changed, and only for GET requests with language=pt-BR. Identifiers, filters, internal tags, versions, dependencies, signatures and other installation metadata remain unchanged. Unknown or changed upstream text stays in English. Not every workflow has been tested.

## How it works

```text
Browser
   |
   +-- original port (5666) ----> trim_nginx / FygoOS
   |
   +-- translated port (5680) --> PT-BR proxy
                                 |-- 18 translated resources in memory
                                 +-- 3 store JSON routes: selective response localization
                                 +-- other requests --> 127.0.0.1:5666
```

Initial tests showed that direct changes to `/usr/trim/www` were reverted by the native web server recovery mechanism. The proxy preserves the monitored web directory without disabling integrity checks or replacing native authentication.

The detailed discovery process, JavaScript changes, language persistence mechanism, and installation architecture are described in [DOCUMENTACAO-TECNICA.md](DOCUMENTACAO-TECNICA.md) (Portuguese). See [README-INSTALADOR.md](README-INSTALADOR.md) for the installer options (Portuguese).

## Test results

| Test | Result |
|---|---|
| Clean v1.0.0 installation (with temporary SHA-256 workaround) | Passed on the NAS |
| Logout/login retaining PT-BR (v3) | Passed on the NAS |
| NAS reboot and automatic proxy startup (v3) | Passed on the NAS |
| Git SHA-1/SHA-256 negotiation | Passed in lab; SHA-256 confirmed on the NAS in v1.0.1 |
| v1.0.1 update over an existing installation | Passed on the NAS using an explicit URL |
| v1.0.2: whitespace handling for interactive input | Passed in lab; NAS confirmation pending |
| FygoOS firmware/build upgrade | Not yet tested |
| v4 on a separate experimental port: App Center | User confirmed functionality on the NAS |
| Integrated v1.1.0 installer | Lab pre-validation and NAS update confirmed; v4 service active and enabled |
| Full NAS reboot with v4 | Not yet confirmed |
| Community descriptions and banners | Outside current coverage |

### Installer changelog

- **v1.0.0:** guided installation, validation, service setup, HTTP checks, and attempted recovery of the previous configuration. Real installation passed with a temporary Git hash workaround.
- **v1.0.1:** automatic SHA-1/SHA-256 negotiation; setting `GIT_DEFAULT_HASH` is no longer necessary. Validation and update confirmed on the NAS.
- **v1.0.2:** preventive trimming of whitespace at the edges of interactive inputs, while retaining rejection of credentials, internal spaces, and invalid URLs. Lab validation passed.
- **v1.1.0:** integration of the v4 proxy and additional validation of the three catalog JSON routes. Integrated update confirmed on the NAS; v4 service active and enabled.

## Troubleshooting and the original interface

```bash
sudo systemctl status fygo-ptbr.service --no-pager
sudo journalctl -u fygo-ptbr.service -n 50 --no-pager
systemctl is-enabled fygo-ptbr.service
```

The endpoint `http://NAS_IP:5680/__fygo_ptbr_health` should return `PT-BR ativo` when the proxy recognizes the original assets. It checks translation status, not overall NAS health.

If anything goes wrong, use the native interface and stop only the custom service:

```bash
sudo systemctl disable --now fygo-ptbr.service
```

This disables automatic startup of the translation; it does not remove its files or NAS data. To re-enable it after checking compatibility:

```bash
sudo systemctl enable --now fygo-ptbr.service
```

Do not use the installer to alter original FygoOS files or bypass compatibility hashes.

## Roadmap and contributions

- Investigate localization of community descriptions, promotional banners, and other remaining app store text.
- Improve translation quality and coverage of other interface components.
- Develop tests for new builds and a translation migration workflow.
- Make the mechanism easier to adapt to additional languages.
- Expand functionality, performance, and security testing.

Issue reports, translation fixes, and contributions are welcome. Remove credentials, private IP addresses, identifiers, and NAS data before sharing screenshots, logs, or configuration.

This project was developed with translation tools and AI assistance, alongside hands-on experimentation and testing. It is not an official FygoOS localization or a manufacturer-affiliated project. See the [repository license](LICENSE); rights to FygoOS and its original resources remain with their respective owners.

**Made in Brazil for the global self-hosted community. 🇧🇷**

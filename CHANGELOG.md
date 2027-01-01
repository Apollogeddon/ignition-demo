# Changelog

## [3.0.0](https://github.com/Apollogeddon/ignition-demo/compare/v2.0.1...v3.0.0) (2027-01-01)


### ⚠ BREAKING CHANGES

* **cluster:** require the ingress controller's namespace, prefix the platform's names with an optional name, and create none of the optional gateway resources by default
* **cluster:** pin the k3s example to a release tag, take an image digest, and read the ignition version from a validated tag
* **cluster:** keep the k3s state in a kubernetes secret, locked by a lease and encrypted with a passphrase, and read infra's through the same backend
* **cluster:** require accept_eula, passed as the chart's acceptEula, and take a local chart_path to test an unreleased chart

### Features

* A deployable k3s environment, a deploy test in ci, and the demo waterworks sample project ([32f1dae](https://github.com/Apollogeddon/ignition-demo/commit/32f1daef3fad02f6938127a3a2c97f86d0be1095))
* **ci:** Add a production compose stack for one docker host, and ignite init --deploy compose ([014e490](https://github.com/Apollogeddon/ignition-demo/commit/014e490cba1a3eb7c9a7bb9f4897abd371170ef6))
* **ci:** Add a production compose stack for one docker host, and ignite init --deploy compose ([82eb603](https://github.com/Apollogeddon/ignition-demo/commit/82eb603e195390f297d97098d4ef34e4d70e399c))
* **ci:** Add ignite init --deploy none and --single-gateway, recorded as choices sync keeps to ([133bd2e](https://github.com/Apollogeddon/ignition-demo/commit/133bd2eaf38bbd09fa08cf16787061165abedcba))
* **ci:** Add ignite init --no-81, so an 8.3-only project gets none of 8.1's files or ci ([f5c4951](https://github.com/Apollogeddon/ignition-demo/commit/f5c4951647fbf7701c530453519411050ff0fad4))
* **ci:** Add ignite, a uvx cli that starts a project from the template and keeps it current ([410073a](https://github.com/Apollogeddon/ignition-demo/commit/410073a4dde1bcbda70d64d089e018c2b02c48c9))
* **ci:** Add ignite's manifest, starter project and templates, so new projects start from here ([8c1d873](https://github.com/Apollogeddon/ignition-demo/commit/8c1d8739932366cd174e506251d7db044c961ac3))
* **ci:** Add the ignite cli, run with uvx, to start a project from the template and sync it ([6a3ff23](https://github.com/Apollogeddon/ignition-demo/commit/6a3ff23ccac73fea4ac2dec1b0606a174c418a0a))
* **ci:** Deploy the k3s environment to a throwaway k3d cluster in ci, so a provider or chart change the cluster refuses fails a check ([f7fa529](https://github.com/Apollogeddon/ignition-demo/commit/f7fa52970fffc2a41bbb0dc6625b935220929ff1))
* **ci:** Ignite init choices: --deploy none, --single-gateway, a clearer doctor and help ([5b9a0cb](https://github.com/Apollogeddon/ignition-demo/commit/5b9a0cba28422f567809f2115405f95168e15ab8))
* **ci:** Resolve ignite sections in copied markdown, so projects get docs without the template's ([388d3da](https://github.com/Apollogeddon/ignition-demo/commit/388d3da6066c5a91ce1c874fd56bb1aebf6f4b84))
* **ci:** Resolve ignite sections in css and 8.1 markers in markdown, for library's docs ([ff542f5](https://github.com/Apollogeddon/ignition-demo/commit/ff542f576d2a5c78e5f57167aa0f4ea725119c4b))
* **ci:** Run tofu tests of the modules and the k3s infra stage, and deploy k3s by a manual run that applies a reviewed, encrypted plan ([5f88e38](https://github.com/Apollogeddon/ignition-demo/commit/5f88e38223edcc80e32bcba7ca2f83309fdf68e6))
* **cluster:** Add sql server and mysql as database engines, so a project isn't tied to postgresql ([0ca1dd2](https://github.com/Apollogeddon/ignition-demo/commit/0ca1dd2386d395f055e697a2768d6a2ed8e6e997))
* **cluster:** Add sql server and mysql as database engines, so a project isn't tied to postgresql ([27f1262](https://github.com/Apollogeddon/ignition-demo/commit/27f126290a90932f95acd818e26d132738ef1eff))
* **cluster:** Back up the database with a nightly pg_dump and the 8.3 gateway through its backup api, pin postgres to 17.12, and size the gateway volumes ([418d9e3](https://github.com/Apollogeddon/ignition-demo/commit/418d9e3e902038cf2477a8e7b64a46a581f72265))
* **cluster:** Deploy staging and prod from the same stages, and document hotfixes and live upgrades ([8fb2f80](https://github.com/Apollogeddon/ignition-demo/commit/8fb2f80a5152e075d63324d27bd1a67e88bf694e))
* **cluster:** Export gateway metrics from its api, with tested alerts, so a pair can be monitored ([3546243](https://github.com/Apollogeddon/ignition-demo/commit/35462431a24f03f4d1cbda7b8035b8c4f4f1eb42))
* **cluster:** Give 8.3 a sql historian for the udts' tag history, so history works on both lines ([0120787](https://github.com/Apollogeddon/ignition-demo/commit/01207879f1e2d0e2f2cc6bcaeb83e6f5aafddb1c))
* **cluster:** Keep the k3s state in a kubernetes secret, locked by a lease and encrypted with a passphrase, and read infra's through the same backend ([11baa24](https://github.com/Apollogeddon/ignition-demo/commit/11baa24babc58fb0f08fb84efc0cb46b8d8939f4))
* **cluster:** Let production use an external postgresql, with db-init.sh for its schema ([7ca6ac9](https://github.com/Apollogeddon/ignition-demo/commit/7ca6ac9fac8f40057b68aba4d14bbfb431a351ab))
* **cluster:** Let production use an external postgresql, with db-init.sh for its schema ([b0d2384](https://github.com/Apollogeddon/ignition-demo/commit/b0d2384ab5f49e9be09491c9245f2bc885e08be4))
* **cluster:** Pass a license key and activation token through the gateway secret, and own that secret in opentofu for charts with existingSecret ([ecfa047](https://github.com/Apollogeddon/ignition-demo/commit/ecfa047e623ce72d075db0df4d37c08444da7646))
* **cluster:** Pin the k3s example to a release tag, take an image digest, and read the ignition version from a validated tag ([f7900af](https://github.com/Apollogeddon/ignition-demo/commit/f7900af9fd68684c8ed8048b3391abdc9ee442f0))
* **cluster:** Require accept_eula, passed as the chart's acceptEula, and take a local chart_path to test an unreleased chart ([63347d0](https://github.com/Apollogeddon/ignition-demo/commit/63347d018d7ced02202384557dc8fc8b15d467c7))
* **cluster:** Require the ingress controller's namespace, prefix the platform's names with an optional name, and create none of the optional gateway resources by default ([11dad2d](https://github.com/Apollogeddon/ignition-demo/commit/11dad2d2dc109a450fa655196c5db8bc898d2963))
* **cluster:** Send hsts from the ingress and check anonymous api calls fail, so e2e proves both ([0d5bf4c](https://github.com/Apollogeddon/ignition-demo/commit/0d5bf4c50ec7a4ce5d950214b239baf836965486))
* **cluster:** Staging and prod on shared stages, hotfix and upgrade runbooks, and a convergence e2e ([5701221](https://github.com/Apollogeddon/ignition-demo/commit/5701221dbf8ce26f8f48221626519e0e70f704ab))
* **cluster:** Take chart_path in the k3s infra stage, to deploy an unreleased ignition-failover chart ([8f5c918](https://github.com/Apollogeddon/ignition-demo/commit/8f5c9180961f76f82c8efb085b5057d8f1a6869f))
* **cluster:** Take the ingress class and namespace, so eks, aks and gke need no edit to the stage ([a46eed3](https://github.com/Apollogeddon/ignition-demo/commit/a46eed31723d6ec8c54a2aeb185466e4a2721a1f))
* **cluster:** Take the ingress class and namespace, so eks, aks and gke need no edit to the stage ([140e149](https://github.com/Apollogeddon/ignition-demo/commit/140e14992bd5600b2e4b5c26e05b1884c1ad6b18))
* **cluster:** Test, monitor, harden and document the template as a best-practice framework ([c175f6d](https://github.com/Apollogeddon/ignition-demo/commit/c175f6d92bed256d787648e0f9fed27a81f48040))
* **database:** Add asset readings, events, online state, units and area order, seeding three days of readings, so the views have trends and an event log on a fresh stack ([0692e9b](https://github.com/Apollogeddon/ignition-demo/commit/0692e9b5b7c131f3bd790d6813b39de8e320e44f))
* **database:** Give each asset a rated capacity, so gauges and load bars have a scale to measure readings against ([c23a3c1](https://github.com/Apollogeddon/ignition-demo/commit/c23a3c1bf5ab7caa5839f80b878eb7491fe82c6c))
* **develop:** Configure an 8.3 develop gateway from a config service, so first run needs no tofu ([fac00c6](https://github.com/Apollogeddon/ignition-demo/commit/fac00c68aa54f5a698bef493bca603ea1ec3a880))
* **develop:** Configure an 8.3 develop gateway from a config service, so first run needs no tofu ([077d11f](https://github.com/Apollogeddon/ignition-demo/commit/077d11f9e9da60e9fd3d1fb187eb5586d3f21b21))
* **docs:** Link the hero to ignition-helm and ignition-tofu, and wrap the screenshot tabs on phones ([04b4945](https://github.com/Apollogeddon/ignition-demo/commit/04b49456dde12c144ffeb3c6134d9a2052fc789e))
* **docs:** Link the hero to ignition-helm and ignition-tofu, and wrap the screenshot tabs on phones ([71bc0be](https://github.com/Apollogeddon/ignition-demo/commit/71bc0beade2b45dba1d2d740e342f5ada79b0689))
* **docs:** Shorten the companion pills to helm charts and opentofu ([9951671](https://github.com/Apollogeddon/ignition-demo/commit/9951671e3f4401f866a2797b7ac252c21c581af0))
* **docs:** Show the hero's companion projects as pills, so they catch the eye without competing ([a447e0b](https://github.com/Apollogeddon/ignition-demo/commit/a447e0becc008534769934ae346046966e2cea02))
* **docs:** Size the companion pills equally, each in its own site's accent colour ([a256731](https://github.com/Apollogeddon/ignition-demo/commit/a2567310fdd9a76ccf4fd8c763d1e6072c44d4cb))
* **projects:** Add an alarms page and a tag history chart, so operators acknowledge the udts' alarms and see the historian's trends ([b6c031e](https://github.com/Apollogeddon/ignition-demo/commit/b6c031e742df7ad2f40fe0db02268288972119a0))
* **projects:** Add an isa-101 hmi design system to library, with its catalog checked by poe styles ([716f861](https://github.com/Apollogeddon/ignition-demo/commit/716f861ba0fdeaf9b7728d83f83034ae7902f516))
* **projects:** Add plant and analytics pages with a symbol schematic, equipment popup, gauges, xy chart and heatmap, so the demo shows perspective's process and analytics components on 8.1 and 8.3 ([317b0bb](https://github.com/Apollogeddon/ignition-demo/commit/317b0bb3f364da8a46d8057b7e0dc5d5e52b36c4))
* **projects:** Add poe adopt, to bring designer-written scripts into the checks with a baseline ([b733444](https://github.com/Apollogeddon/ignition-demo/commit/b733444458d3077a12be512f120488a5eff09fff))
* **projects:** Add poe scaffold and skills for scripts, queries, views, udts and adopting scripts ([2e0c8b4](https://github.com/Apollogeddon/ignition-demo/commit/2e0c8b4648dffaa87c6ab1a4c955aca4e9eb47ff))
* **projects:** Add the plant and analytics script modules and an hourly readings query, so the new pages' symbol states, gauges, chart and heatmap are shaped and tested outside the gateway ([4b74bb0](https://github.com/Apollogeddon/ignition-demo/commit/4b74bb0273d3fb4194762a0170d91da6aaf3c464))
* **projects:** Add the recordEvent gateway message handler and the overview, asset and event scripts and named queries behind the views, tested outside the gateway ([e8e319f](https://github.com/Apollogeddon/ignition-demo/commit/e8e319fb0944f7525fe542a7f8fb2f21615c8358))
* **projects:** An hmi and a web look on the same views, switched in the header ([a50e517](https://github.com/Apollogeddon/ignition-demo/commit/a50e5174ad99ec45246141dd0d1fedeea4b6378f))
* **projects:** An isa-101 hmi design system in library, starter views on it, and context for agents ([49716c2](https://github.com/Apollogeddon/ignition-demo/commit/49716c291c3dd15d91eea47c45da401fd0a0347e))
* **projects:** Build the starter and scaffolds on the hmi classes, and add poe scaffold project ([e7111eb](https://github.com/Apollogeddon/ignition-demo/commit/e7111eb010de81b24ed19770420f707b36c9a7b2))
* **projects:** Check scripts inside views with poe views, and flag transforms holding logic ([a5814aa](https://github.com/Apollogeddon/ignition-demo/commit/a5814aab5bf415636f2fd72fc5577a445922fec6))
* **projects:** Drive the asset tags from a gateway timer's plant model, so the views show a live process the operator can start and stop ([c3bce2a](https://github.com/Apollogeddon/ignition-demo/commit/c3bce2af9fa5600d23bf0da9a9b37b992399e81a))
* **projects:** Generate 8.1 gateway message handlers from ignition/message/*/handleMessage.py, so a handler is written once for both lines ([ca1f9ce](https://github.com/Apollogeddon/ignition-demo/commit/ca1f9ce46921cd177b1b705bb97ac6135374aac8))
* **projects:** Give every view an hmi and a web look from session.custom.skin, with a header switch ([e37bc8a](https://github.com/Apollogeddon/ignition-demo/commit/e37bc8a9e8ff0e4a4ae638544be8067ba092c0c5))
* **projects:** Mark an abnormal value with an indicator bar, not a filled block, as isa-101 advises ([f61045e](https://github.com/Apollogeddon/ignition-demo/commit/f61045ed0b097cb17734cface99d1fe11451dbc7))
* **projects:** Put the alarm tables in tabs and restyle them, so each gets the card's full height and matches the app ([68de9cd](https://github.com/Apollogeddon/ignition-demo/commit/68de9cdec5e9beea3faf27dd6d1450f3ef143948))
* **projects:** Replace the home view with overview, assets and events pages under a docked header, with kpi cards, charts and message-driven panels ([ad8148f](https://github.com/Apollogeddon/ignition-demo/commit/ad8148fa2c25f899d2d36154c2a02b9f32098839))
* **projects:** Restyle waterworks onto the hmi classes, greys for normal and muted media colours ([81a6f3c](https://github.com/Apollogeddon/ignition-demo/commit/81a6f3cf509b6727cd95c22b6c12be8502cd9b85))
* **projects:** Restyle waterworks onto the hmi classes, greys for normal and muted media colours ([a6e4183](https://github.com/Apollogeddon/ignition-demo/commit/a6e4183d703170e30f05b9df86397bfa075c5169))


### Bug Fixes

* **ci:** Have ignite doctor compare node with package.json's engines, as it passed node 22 for &gt;=24 ([9ba3641](https://github.com/Apollogeddon/ignition-demo/commit/9ba3641f1482a287151820563dbadd077fa19415))
* **ci:** Keep compose on postgresql 17, and make merge wait for e2e (compose) ([cca37b3](https://github.com/Apollogeddon/ignition-demo/commit/cca37b3e8baffaa08f728bb2e7ab611ec79f0967))
* **ci:** Make merge wait for e2e (compose), and list only the e2e jobs a project has ([4730e25](https://github.com/Apollogeddon/ignition-demo/commit/4730e25002287fc275e95dc540879e9538f69f29))
* **ci:** Match the 8.1 marker by a pattern the workflow lacks, so the 8.3-only check passes ([3881268](https://github.com/Apollogeddon/ignition-demo/commit/38812687017287e7817d9c2ff2f861e1d0bd07b4))
* **ci:** Read the pr title at run time, so a re-run after a retitle checks the new one ([363e607](https://github.com/Apollogeddon/ignition-demo/commit/363e6079bb49852a0248d5a11586635cb765a11f))
* **ci:** Skip npm manifests in the ignition version check, and let patch (projects) open its pr ([9482f8a](https://github.com/Apollogeddon/ignition-demo/commit/9482f8ac35cd8be17e16ed062d3b9074764d6f6a))
* **ci:** Unblock the version check, the patch PR and the stuck /projects bumps ([6e33be6](https://github.com/Apollogeddon/ignition-demo/commit/6e33be69154a51b0ce235c21632fe09e1c877400))
* **cluster:** Allow ignition provider 1.3 in the config stages, so they can use the historian resource ([574134f](https://github.com/Apollogeddon/ignition-demo/commit/574134f17db67f37b8e10152206fc7dab49fbdbe))
* **cluster:** Install ignition-failover 5.0.0, so the gateways pair, route and load the 8.3 jdbc drivers ([adb0369](https://github.com/Apollogeddon/ignition-demo/commit/adb03694ac64ce772fab0b10c2f46f71780b1a2a))
* **cluster:** Install ignition-failover 5.1.0 and pass the secret hash through podannotations, so a first install no longer restarts the pair under the config stage ([11b537f](https://github.com/Apollogeddon/ignition-demo/commit/11b537fc7edbb85591775e2270cd1694ecf107dc))
* **cluster:** Install ignition-failover 5.1.1, so a backup that stays active and out of sync beside its master is restarted and pairs again ([05561bd](https://github.com/Apollogeddon/ignition-demo/commit/05561bdd0fa32a0a3046d8a930988bc71b50fec2))
* **cluster:** Install ignition-failover 5.1.4, so a backup's sync no longer breaks its gan link ([2e4d8f9](https://github.com/Apollogeddon/ignition-demo/commit/2e4d8f9f0f6e91ee89df35e8a159413fe6cbea9e))
* **cluster:** Install the gateway atomically and hash chart_path into the release, so a timed-out install retries and a local chart edit upgrades ([4586834](https://github.com/Apollogeddon/ignition-demo/commit/458683484c887e55ea337d54978e04794b599247))
* **cluster:** Lock the ignition provider at 1.3.0, so the config stages install the release that adds the historian provider ([240ae99](https://github.com/Apollogeddon/ignition-demo/commit/240ae99de1e1497e5eb21e0621a1df32baab943b))
* **cluster:** Need provider 1.3.1, which takes the gateway's sql server driver name ([7146aed](https://github.com/Apollogeddon/ignition-demo/commit/7146aedf3b766da30b192f5db17c1a062401878b))
* **cluster:** Require whole months of historian pruning, so a fraction fails validation rather than the plan ([0e63206](https://github.com/Apollogeddon/ignition-demo/commit/0e63206c73cc27eaf5b5e12cce5e0c994c402a82))
* **cluster:** Roll the gateways when the secret they take through existingSecret changes, as the chart has no pod annotations ([78bf060](https://github.com/Apollogeddon/ignition-demo/commit/78bf06009ac749df57303e812eb1fa742fcfd8c4))
* **cluster:** Scale the backup check's wait with WAIT_SECONDS, so the stubbed e2e tests stay fast ([47f61f8](https://github.com/Apollogeddon/ignition-demo/commit/47f61f8a1a0c2255d33e38102890188cb3064271))
* **cluster:** Serve the k3s ingress on websecure only with an http redirect, and fail the plan when the api key needs tls the ingress lacks ([234996f](https://github.com/Apollogeddon/ignition-demo/commit/234996f9cb4982573c237d363e5e379ae135fd82))
* **cluster:** Set runAsNonRoot on every container, as kubernetes provider 3.5 sends it unset as false and pod security rejects the database ([ef2ed3f](https://github.com/Apollogeddon/ignition-demo/commit/ef2ed3f67748156a050cbf302620b94d6d99de8c))
* **cluster:** Ship the k3s example with accept_eula commented out, so copying it doesn't accept the eula for the user ([5d9ef9c](https://github.com/Apollogeddon/ignition-demo/commit/5d9ef9cc63d5886d5671b5b349e3895ca991a6d5))
* **cluster:** Wait for the database and retry the gateway backup, so a backup job's new pod survives the seconds before its network policy admits it ([9d246fb](https://github.com/Apollogeddon/ignition-demo/commit/9d246fb63f206f53e4227642ff28e7a1496fd56e))
* **cluster:** Wait for the redundant peer before a gateway backup ([5881a2d](https://github.com/Apollogeddon/ignition-demo/commit/5881a2d657cf33582cf78e7604598113eaa0ebab))
* **cluster:** Wait for the redundant peer before a gateway backup, so a reconnect can't fail it ([cbec7aa](https://github.com/Apollogeddon/ignition-demo/commit/cbec7aa994d404437e181b6295b2707ccd78aba8))
* **deps:** Bump @fontsource/inter from 5.3.2 to 6.0.0 in /webpage ([#139](https://github.com/Apollogeddon/ignition-demo/issues/139)) ([e171eb8](https://github.com/Apollogeddon/ignition-demo/commit/e171eb815ff6801cd387f1183731a13b2487815f))
* **deps:** Bump astro ([#141](https://github.com/Apollogeddon/ignition-demo/issues/141)) ([7a44d4b](https://github.com/Apollogeddon/ignition-demo/commit/7a44d4b364d307f5190b410fd4f49bbcf2331470))
* **deps:** Bump astro ([#75](https://github.com/Apollogeddon/ignition-demo/issues/75)) ([d57ccdb](https://github.com/Apollogeddon/ignition-demo/commit/d57ccdbeeb8d0a9234bda2d298d4676be0b6b0b6))
* **deps:** Bump astro ([#78](https://github.com/Apollogeddon/ignition-demo/issues/78)) ([437d63b](https://github.com/Apollogeddon/ignition-demo/commit/437d63b135836860e334eaf884c01f4fdc088963))
* **deps:** Bump astro-mermaid ([#110](https://github.com/Apollogeddon/ignition-demo/issues/110)) ([17ffee4](https://github.com/Apollogeddon/ignition-demo/commit/17ffee4d14f42b578b670bece64734ffcbe46dda))
* **deps:** Bump dompurify from 3.4.16 to 3.4.17 in /webpage ([#70](https://github.com/Apollogeddon/ignition-demo/issues/70)) ([f5c8d0b](https://github.com/Apollogeddon/ignition-demo/commit/f5c8d0bcca97ec0a9c1b5e1895695e45017b7e4d))
* **deps:** Bump dompurify from 3.4.17 to 3.5.1 in /webpage ([#122](https://github.com/Apollogeddon/ignition-demo/issues/122)) ([1ad14b8](https://github.com/Apollogeddon/ignition-demo/commit/1ad14b86160fd8ac62aaf0295ec5b32c61ba8644))
* **deps:** Bump es-toolkit from 1.52.0 to 1.54.0 in /webpage ([#134](https://github.com/Apollogeddon/ignition-demo/issues/134)) ([f237ecc](https://github.com/Apollogeddon/ignition-demo/commit/f237ecca09f8e2e51191db51db8b8a207f75b9e2))
* **deps:** Bump fast-uri from 3.1.8 to 3.1.9 ([#71](https://github.com/Apollogeddon/ignition-demo/issues/71)) ([9bf277b](https://github.com/Apollogeddon/ignition-demo/commit/9bf277b1f3ad2a37da1aad43d4f875a3b3258c8a))
* **deps:** Bump fast-uri from 3.1.8 to 3.1.9 in /webpage ([#72](https://github.com/Apollogeddon/ignition-demo/issues/72)) ([c6f66c9](https://github.com/Apollogeddon/ignition-demo/commit/c6f66c986645f72f02d8d2b450a1179b7f9ed2f3))
* **deps:** Bump filelock, virtualenv and vermin in /projects together, past their advisories ([ec627b9](https://github.com/Apollogeddon/ignition-demo/commit/ec627b99bafc743b48ab12580ddc1398bc0a220e))
* **deps:** Bump forgepy[toolchain] from v1.0.0 to 1.1.1 in /projects ([#84](https://github.com/Apollogeddon/ignition-demo/issues/84)) ([6a3ae40](https://github.com/Apollogeddon/ignition-demo/commit/6a3ae40307ec8e2b9aea1d1fa2194617e1779489))
* **deps:** Bump forgepy[toolchain] from v1.1.1 to 1.1.2 in /projects ([#101](https://github.com/Apollogeddon/ignition-demo/issues/101)) ([ed27f20](https://github.com/Apollogeddon/ignition-demo/commit/ed27f2063bd557cf500736dbc7039d90d574e48d))
* **deps:** Bump hashicorp/kubernetes ([#63](https://github.com/Apollogeddon/ignition-demo/issues/63)) ([b9e8cec](https://github.com/Apollogeddon/ignition-demo/commit/b9e8cec7aa6f04b220abc95899ee4456d656ce74))
* **deps:** Bump hashicorp/kubernetes ([#77](https://github.com/Apollogeddon/ignition-demo/issues/77)) ([104af99](https://github.com/Apollogeddon/ignition-demo/commit/104af9960f9d4e78011d9bba1f9de0f277975539))
* **deps:** Bump inductiveautomation/ignition from 8.1.55 to 8.1.56 in /gateway/base/8.1 ([#98](https://github.com/Apollogeddon/ignition-demo/issues/98)) ([fe6c33c](https://github.com/Apollogeddon/ignition-demo/commit/fe6c33cbb03d8fca464bafcb9a5e257c64aedf05))
* **deps:** Bump lefthook ([#100](https://github.com/Apollogeddon/ignition-demo/issues/100)) ([ce2893b](https://github.com/Apollogeddon/ignition-demo/commit/ce2893baa237e6adf1a7b346fc7c5ed2b60024f8))
* **deps:** Bump library/alpine in /compose in the compose group ([#126](https://github.com/Apollogeddon/ignition-demo/issues/126)) ([dc51e3a](https://github.com/Apollogeddon/ignition-demo/commit/dc51e3ab711777295f83a802970eaadb786e0482))
* **deps:** Bump markdownlint-cli2 ([#85](https://github.com/Apollogeddon/ignition-demo/issues/85)) ([b9f6069](https://github.com/Apollogeddon/ignition-demo/commit/b9f6069c710584b3cd253ead04c254299eea2441))
* **deps:** Bump sharp ([#121](https://github.com/Apollogeddon/ignition-demo/issues/121)) ([4ef21e4](https://github.com/Apollogeddon/ignition-demo/commit/4ef21e4dfc2bea4910eb205a225ee453c9fa63a8))
* **deps:** Bump the apollogeddon group across 2 directories with 1 update ([#60](https://github.com/Apollogeddon/ignition-demo/issues/60)) ([cd50dc2](https://github.com/Apollogeddon/ignition-demo/commit/cd50dc288acdec745547058a1b79ccc165c06760))
* **deps:** Bump the apollogeddon group across 2 directories with 1 update ([#73](https://github.com/Apollogeddon/ignition-demo/issues/73)) ([578b069](https://github.com/Apollogeddon/ignition-demo/commit/578b069f186f4d1620f0bda44d88c57160d17b95))
* **deps:** Bump the apollogeddon group across 2 directories with 1 update ([#82](https://github.com/Apollogeddon/ignition-demo/issues/82)) ([cbc8483](https://github.com/Apollogeddon/ignition-demo/commit/cbc848317ab07ffe9ed4e637019ecb4c43be536d))
* **deps:** Bump the compose group in /compose with 3 updates ([#113](https://github.com/Apollogeddon/ignition-demo/issues/113)) ([74b4963](https://github.com/Apollogeddon/ignition-demo/commit/74b4963ba4d7fcc6c3e027ad5507badfd4a8c8b2))
* **deps:** Bump the dependencies group across 1 directory with 2 updates ([#119](https://github.com/Apollogeddon/ignition-demo/issues/119)) ([9fcd51f](https://github.com/Apollogeddon/ignition-demo/commit/9fcd51fcef4c2b872d536081c14c5bc61fe05472))
* **deps:** Bump the dependencies group across 1 directory with 2 updates ([#124](https://github.com/Apollogeddon/ignition-demo/issues/124)) ([24f2c31](https://github.com/Apollogeddon/ignition-demo/commit/24f2c31ce0e8367c2742a39694d0afa6f80d2c46))
* **deps:** Bump the dependencies group across 1 directory with 2 updates ([#130](https://github.com/Apollogeddon/ignition-demo/issues/130)) ([d6fd7b0](https://github.com/Apollogeddon/ignition-demo/commit/d6fd7b09f0aec71b3837ce3369f5447a5062caf5))
* **deps:** Bump the dependencies group across 1 directory with 2 updates ([#137](https://github.com/Apollogeddon/ignition-demo/issues/137)) ([efd6793](https://github.com/Apollogeddon/ignition-demo/commit/efd67933e6910344bb92dae136f414c3b36ade96))
* **deps:** Bump the dependencies group across 1 directory with 2 updates ([#140](https://github.com/Apollogeddon/ignition-demo/issues/140)) ([fee971e](https://github.com/Apollogeddon/ignition-demo/commit/fee971e1b1b8378cd89d60d9e409480f05697916))
* **deps:** Bump the dependencies group across 1 directory with 2 updates ([#61](https://github.com/Apollogeddon/ignition-demo/issues/61)) ([72fc1e1](https://github.com/Apollogeddon/ignition-demo/commit/72fc1e1fe4cb0e17f1353b8084d54055654bb1d5))
* **deps:** Bump the dependencies group across 1 directory with 2 updates ([#76](https://github.com/Apollogeddon/ignition-demo/issues/76)) ([2daf084](https://github.com/Apollogeddon/ignition-demo/commit/2daf08453bcdf0eb5842d6eaa480ce6281ed0420))
* **deps:** Bump the dependencies group across 1 directory with 3 updates ([#123](https://github.com/Apollogeddon/ignition-demo/issues/123)) ([ca6baf5](https://github.com/Apollogeddon/ignition-demo/commit/ca6baf5cd4cf8d3ee37ab9df9f0f3f706ce6f621))
* **deps:** Bump the dependencies group across 1 directory with 3 updates ([#129](https://github.com/Apollogeddon/ignition-demo/issues/129)) ([6d9bda6](https://github.com/Apollogeddon/ignition-demo/commit/6d9bda654f4706001e48f1a8c1d79a3b884635b1))
* **deps:** Bump the dependencies group across 1 directory with 3 updates ([#133](https://github.com/Apollogeddon/ignition-demo/issues/133)) ([88e00b2](https://github.com/Apollogeddon/ignition-demo/commit/88e00b26ed0af28369a46da7205cf8d8fce24414))
* **deps:** Bump the dependencies group across 1 directory with 3 updates ([#68](https://github.com/Apollogeddon/ignition-demo/issues/68)) ([5498bb5](https://github.com/Apollogeddon/ignition-demo/commit/5498bb5b2e514532a6ed7c30489d684fa7bc2add))
* **deps:** Bump the dependencies group across 1 directory with 3 updates ([#80](https://github.com/Apollogeddon/ignition-demo/issues/80)) ([c242588](https://github.com/Apollogeddon/ignition-demo/commit/c242588f4a9fcb5f5bc61f1325f09be75fefd031))
* **deps:** Bump the dependencies group across 2 directories with 3 updates ([#74](https://github.com/Apollogeddon/ignition-demo/issues/74)) ([a0be711](https://github.com/Apollogeddon/ignition-demo/commit/a0be7115062edb37e5dc1550400ddca2aad0315c))
* **deps:** Bump the dependencies group across 2 directories with 3 updates ([#79](https://github.com/Apollogeddon/ignition-demo/issues/79)) ([3f190b7](https://github.com/Apollogeddon/ignition-demo/commit/3f190b77a4be27051a34afc394896b7c6527ac28))
* **deps:** Bump typescript from 6.0.3 to 7.0.2 in /webpage ([#102](https://github.com/Apollogeddon/ignition-demo/issues/102)) ([35d5066](https://github.com/Apollogeddon/ignition-demo/commit/35d50660dfc2bf1bcf14aef4a111746cf43c305c))
* **deps:** Bump vermin ([#135](https://github.com/Apollogeddon/ignition-demo/issues/135)) ([2c75d77](https://github.com/Apollogeddon/ignition-demo/commit/2c75d77442256e433f929eccb0e690bb013e706a))
* **deps:** Keep compose on postgresql 17, as 19 can't open 17's data and moved its data path ([e1a8453](https://github.com/Apollogeddon/ignition-demo/commit/e1a8453c1220273048681ce9ca8fc42cb8a51864))
* **docs:** Darken light-mode links and mermaid's dark labels, so both clear 4.5:1 contrast ([aefbcb7](https://github.com/Apollogeddon/ignition-demo/commit/aefbcb71ba2e5f40d5c2d09ca558073b3fb60868))
* **docs:** Fit the site's header and content to every phone width, so no link wraps or page scrolls ([16f21ee](https://github.com/Apollogeddon/ignition-demo/commit/16f21ee75b4f36251ff68fa8be74f2746d93687d))
* **docs:** Fit the site's header and content to every phone width, so no link wraps or page scrolls ([a763126](https://github.com/Apollogeddon/ignition-demo/commit/a763126b6bc35d4a1e8aeb3bd33933a6837e16de))
* **docs:** Hide the sidebar's own scrollbar until hovered, so the page shows one scrollbar ([e17d71c](https://github.com/Apollogeddon/ignition-demo/commit/e17d71c14082b36b38057cd079994b402839f6f4))
* **docs:** Hide the sidebar's own scrollbar until hovered, so the page shows one scrollbar ([628a263](https://github.com/Apollogeddon/ignition-demo/commit/628a263443b8c93639b48146e09d07b422522d5c))
* **docs:** Hide the sidebar's scrollbar entirely, as its menu scrolls by wheel, trackpad and keys ([4b8711f](https://github.com/Apollogeddon/ignition-demo/commit/4b8711fe5d3a5bfc3e0730b16ef67a82adebce70))
* **docs:** Keep the navbar, hero and docs tables inside a phone's width, so mobile browsers don't zoom the pages out ([df5bf7e](https://github.com/Apollogeddon/ignition-demo/commit/df5bf7ec366b519cd757418cde8d96fa8b7b09a0))
* **projects:** Bind two chart outlines to the panel colour, and tell /new-query to hit the seed ([f8b2bdb](https://github.com/Apollogeddon/ignition-demo/commit/f8b2bdb0873529b2c535b6fcc072364ffd1a591e))
* **projects:** Bind two chart outlines to the panel colour, so both looks match ([639a07d](https://github.com/Apollogeddon/ignition-demo/commit/639a07da053a9553d9782c66ef14242b83dd7bdd))
* **projects:** Create the asset instances from the process timer once the database answers, so a new 8.3 gateway gets them after its config stage ([e5ff8cc](https://github.com/Apollogeddon/ignition-demo/commit/e5ff8cc8af59c330eef15f3a089ebcd1a39a1a6a))
* **projects:** Drop the heatmap's numbers on tablets too, so its narrow cells don't overlap ([306fefe](https://github.com/Apollogeddon/ignition-demo/commit/306fefe76ba38cb8f3f57384207ab2f675e4aa9b))
* **projects:** Drop the starter's developer panel, as build guidance belongs in the harness ([a82ba2e](https://github.com/Apollogeddon/ignition-demo/commit/a82ba2e16d5529f8db89e539844e98a245e10c08))
* **projects:** Keep an operator's reset, retry a failed reading log and disable start until the state is known, so the live process never undoes an operator ([3a8a8c5](https://github.com/Apollogeddon/ignition-demo/commit/3a8a8c5723c91aea41c10e4fe9e60f0f485ce53d))
* **projects:** Narrow the page links on phones, so all six fit the header ([a932d55](https://github.com/Apollogeddon/ignition-demo/commit/a932d55c737ee02e642453aafdaaea23cbe8306a))
* **projects:** Split the plant schematic into a container per stage and wrap kpi cards below desktop width, so neither bunches up on a tablet or phone ([ad79999](https://github.com/Apollogeddon/ignition-demo/commit/ad79999efe7ba12cf91d46101e9aea208bcb4362))
* **projects:** Stack the views on phones and keep the plant schematic scrollable, so every page fits a small screen ([00bdfe4](https://github.com/Apollogeddon/ignition-demo/commit/00bdfe4ed379e7de635f73878bc5b8a0121e50a7))
* **projects:** Start tank levels empty rather than at zero, so a new gateway records no false low level ([aeaf46e](https://github.com/Apollogeddon/ignition-demo/commit/aeaf46ecedd971e0016c6d32e8608e456ae3e42c))
* **projects:** Treat a missing connection banner as connected, as 8.3 only adds it on a drop ([b75243a](https://github.com/Apollogeddon/ignition-demo/commit/b75243a6ac025f78d84fa0dfaed4e8f76749d7a6))

## [2.0.1](https://github.com/Apollogeddon/ignition-demo/compare/v2.0.0...v2.0.1) (2026-10-16)


### Bug Fixes

* **deps:** Bump the apollogeddon group across 2 directories with 1 update ([#57](https://github.com/Apollogeddon/ignition-demo/issues/57)) ([3b907fd](https://github.com/Apollogeddon/ignition-demo/commit/3b907fd45ed5bae49a6d91a088cf377152bab0ba))

## [2.0.0](https://github.com/Apollogeddon/ignition-demo/compare/v1.2.3...v2.0.0) (2026-10-16)


### ⚠ BREAKING CHANGES

* secure API key defaults, Dependabot for Ignition and providers, test the published image ([#46](https://github.com/Apollogeddon/ignition-demo/issues/46))

### Bug Fixes

* **ci:** Lower-case the owner in the published image's reference ([#53](https://github.com/Apollogeddon/ignition-demo/issues/53)) ([be13d1a](https://github.com/Apollogeddon/ignition-demo/commit/be13d1a9fc10354fd9a81c78abef5cd07ec22b6d))
* **deps:** Bump astro ([#47](https://github.com/Apollogeddon/ignition-demo/issues/47)) ([8a96306](https://github.com/Apollogeddon/ignition-demo/commit/8a963061ef51c27879b680a515f35596fe87ef81))
* **deps:** Bump the apollogeddon group across 2 directories with 1 update ([#48](https://github.com/Apollogeddon/ignition-demo/issues/48)) ([9e9ca2a](https://github.com/Apollogeddon/ignition-demo/commit/9e9ca2acab3fb8a945855e69094d9f00c9e7bd6d))
* **deps:** Bump the providers group across 3 directories with 1 update ([#49](https://github.com/Apollogeddon/ignition-demo/issues/49)) ([025dba2](https://github.com/Apollogeddon/ignition-demo/commit/025dba20f809d00a6c857377c8b358e019fee21e))
* **deps:** Take ignition-failover 4.2.6, the ignition provider 1.2.4 and forgepy 1.0.0 ([#56](https://github.com/Apollogeddon/ignition-demo/issues/56)) ([8f54d66](https://github.com/Apollogeddon/ignition-demo/commit/8f54d661183bbaac65acbd09378b784047779b15))
* Restart the trial reset backoff when the trial runs again, and drop an unneeded forwarded-header flag ([#52](https://github.com/Apollogeddon/ignition-demo/issues/52)) ([a3638aa](https://github.com/Apollogeddon/ignition-demo/commit/a3638aaf075efad2d87fa79844de2d0a4c5692f5))
* Review 4 findings (trial keepalive JSON and backoff, forwarded-header trust, lock files, forgepy, OpenTofu pin) ([#51](https://github.com/Apollogeddon/ignition-demo/issues/51)) ([ac72a04](https://github.com/Apollogeddon/ignition-demo/commit/ac72a042b0643dcc09ff010a85390791452b7946))
* Secure API key defaults, Dependabot for Ignition and providers, test the published image ([#46](https://github.com/Apollogeddon/ignition-demo/issues/46)) ([adc551b](https://github.com/Apollogeddon/ignition-demo/commit/adc551bae59bd44703dd0066977420a2b203b325))

## [1.2.3](https://github.com/Apollogeddon/ignition-demo/compare/v1.2.2...v1.2.3) (2026-10-12)


### Bug Fixes

* **cluster:** Deploy ignition-failover 4.2.5 and take ignition provider releases from 1.2.3 ([81184b8](https://github.com/Apollogeddon/ignition-demo/commit/81184b80fe3154381ac549e9fc8d70af27d95bb3))
* **cluster:** Deploy ignition-failover 4.2.5, which bundles ignition-common 3.3.2 ([fc1280d](https://github.com/Apollogeddon/ignition-demo/commit/fc1280d1ccceb2295400bf10a0dff19509a9c60a))
* **cluster:** Take ignition provider patch releases from 1.2.3, which shows cleared fields as drift ([17ed7e5](https://github.com/Apollogeddon/ignition-demo/commit/17ed7e5862348593c8b677c06b671c76ef639924))

## [1.2.2](https://github.com/Apollogeddon/ignition-demo/compare/v1.2.1...v1.2.2) (2026-10-12)


### Bug Fixes

* **develop:** Publish the gateway and database ports on 127.0.0.1 only ([#42](https://github.com/Apollogeddon/ignition-demo/issues/42)) ([489b252](https://github.com/Apollogeddon/ignition-demo/commit/489b252e691b86ef287371d59ffc61e6abbaf3fa))

## [1.2.1](https://github.com/Apollogeddon/ignition-demo/compare/v1.2.0...v1.2.1) (2026-10-12)


### Bug Fixes

* **cluster:** Deploy ignition-failover 4.2.3, and pin the ignition provider to 1.2 patch releases ([f3f1368](https://github.com/Apollogeddon/ignition-demo/commit/f3f1368a521012efd4593a7973d1187a47f0c5b9))
* **cluster:** Deploy ignition-failover 4.2.3, which redoes an interrupted data volume seed ([381b54c](https://github.com/Apollogeddon/ignition-demo/commit/381b54c8ab8ab46220159488ae20c144bcc152e3))
* **cluster:** Take ignition provider patch releases from 1.2.2, with the shared module stating its minimum ([584889a](https://github.com/Apollogeddon/ignition-demo/commit/584889a120ddd6accd2f7d7f72362ac2882fa59c))

## [1.2.0](https://github.com/Apollogeddon/ignition-demo/compare/v1.1.3...v1.2.0) (2026-10-11)


### Features

* **cluster:** Give the database startup and liveness probes beside its readiness probe ([c0de8ae](https://github.com/Apollogeddon/ignition-demo/commit/c0de8ae896a01a27aaaad22183925ff695a5956f))
* **cluster:** Probe every workload and close the chart's helper pods to ingress ([5ea2cf7](https://github.com/Apollogeddon/ignition-demo/commit/5ea2cf74a83b5e762b0b534520ebd44c23f5b9c4))
* **cluster:** State the gateway's probes and close the chart's helper pods to ingress ([953f238](https://github.com/Apollogeddon/ignition-demo/commit/953f2380fd538c6a9b8966fc609192abc6cea741))


### Bug Fixes

* **deps:** Override smol-toml to 1.9 past markdownlint-cli2's exact pin ([#39](https://github.com/Apollogeddon/ignition-demo/issues/39)) ([0430fa9](https://github.com/Apollogeddon/ignition-demo/commit/0430fa9aa9bb3a5bfbe0c256ae39fc41b540b781))
* **webpage:** Meet WCAG 2.2 AA and check the site's links and accessibility in CI ([#38](https://github.com/Apollogeddon/ignition-demo/issues/38)) ([c50cc83](https://github.com/Apollogeddon/ignition-demo/commit/c50cc83754d6b9dc2ee8f685ca82105e11f4b16e))

## [1.1.3](https://github.com/Apollogeddon/ignition-demo/compare/v1.1.2...v1.1.3) (2026-10-10)


### Bug Fixes

* **deps:** Bump @apollogeddon/forgejs ([#28](https://github.com/Apollogeddon/ignition-demo/issues/28)) ([837b058](https://github.com/Apollogeddon/ignition-demo/commit/837b058de31ad20767e9a683f54a84fbab90dc8d))

## [1.1.2](https://github.com/Apollogeddon/ignition-demo/compare/v1.1.1...v1.1.2) (2026-10-10)


### Bug Fixes

* **deps:** Bump forgejs to 4.0.0 and let Dependabot update it ([114c8d0](https://github.com/Apollogeddon/ignition-demo/commit/114c8d0084fc97e5e167389f679b118ba225a53b))
* **deps:** Bump forgejs to 4.0.0, which bundles with tsdown instead of tsup ([7d486f0](https://github.com/Apollogeddon/ignition-demo/commit/7d486f0d8e344d3dbf283ff831fd9b473931fb22))
* **deps:** Bump the dependencies group across 1 directory with 2 updates ([#23](https://github.com/Apollogeddon/ignition-demo/issues/23)) ([2999aac](https://github.com/Apollogeddon/ignition-demo/commit/2999aacdd642eb8d36a2fcb2e5eb6466d039e9bc))

## [1.1.1](https://github.com/Apollogeddon/ignition-demo/compare/v1.1.0...v1.1.1) (2026-10-10)


### Bug Fixes

* **deps:** Override katex to a patched version ([#20](https://github.com/Apollogeddon/ignition-demo/issues/20)) ([b280938](https://github.com/Apollogeddon/ignition-demo/commit/b280938f27b5f42be3f0ca4ac19ae7d168b78451))

## [1.1.0](https://github.com/Apollogeddon/ignition-demo/compare/v1.0.0...v1.1.0) (2026-10-09)


### Features

* **tofu:** Require ignition provider ~&gt; 1.1 and install it from a release ([bd7b3f7](https://github.com/Apollogeddon/ignition-demo/commit/bd7b3f75ae1d65c01c7e79fe88e218bdd0c0bc1e))

## 1.0.0 (2026-10-08)


### Features

* Check the projects with forgepy and version the gateway images ([c99717e](https://github.com/Apollogeddon/ignition-demo/commit/c99717e6287eb12b641fa7d10c4663b68369f1e8))

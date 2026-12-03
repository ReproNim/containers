# Contributing

To add a BIDS App, list it in the [BIDS website's `apps.yml`](https://github.com/bids-standard/bids-website/blob/main/data/tools/apps.yml) with its Docker Hub image (`dh:`) or GitHub Container Registry (`ghcr:`).
The next builder run here picks it up, as long as the image has a versioned tag (not just `latest`).

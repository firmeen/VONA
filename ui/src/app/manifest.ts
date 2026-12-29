import type { MetadataRoute } from "next";

import { brand } from "@/config/brand";

export default function manifest(): MetadataRoute.Manifest {
  return {
    name: brand.product, short_name: brand.shortName, description: brand.description,
    start_url: "/", display: "standalone", lang: brand.defaults.uiLanguage,
    icons: [{ src: brand.assets.icon, sizes: "512x512", type: "image/png" }],
  };
}

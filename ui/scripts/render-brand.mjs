// Re-render the PNG fallbacks from the original vectors with Next's Sharp dependency.
import { readFileSync, writeFileSync } from "node:fs";
import sharp from "sharp";

const asset = name => readFileSync("public/brand/" + name + ".svg");
const png = size => sharp(asset("mark"), { density: 1200 }).resize(size, size).png().toBuffer();
writeFileSync("public/brand/icon.png", await png(512));
const icon = await png(64);
const header = Buffer.alloc(22);
header.writeUInt16LE(1, 2);
header.writeUInt16LE(1, 4);
header[6] = header[7] = 64;
header.writeUInt16LE(1, 10);
header.writeUInt16LE(32, 12);
header.writeUInt32LE(icon.length, 14);
header.writeUInt32LE(header.length, 18);
writeFileSync("src/app/favicon.ico", Buffer.concat([header, icon]));
const social = sharp({ create: { width: 1200, height: 630, channels: 3, background: "#0B0D12" } });
const layer = async (file, width, left, top) => ({
    input: await sharp(asset(file), { density: 360 }).resize(width).png().toBuffer(), left, top,
});
await social.composite([await layer("vona-dark", 498, 90, 250), await layer("voice", 600, 600, 136)])
    .png().toFile("public/brand/social.png");

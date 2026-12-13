// Remove EXIF, GPS, and other metadata from images in place. sharp drops metadata
// unless asked to keep it; rotate() first applies the camera's orientation flag.
import { readFile, writeFile } from 'node:fs/promises';
import sharp from 'sharp';

const files = process.argv.slice(2);
if (files.length === 0) {
	console.error('usage: npm run strip-image -- <file> [<file> ...]');
	process.exit(1);
}
for (const file of files) {
	const output = await sharp(await readFile(file)).rotate().toBuffer();
	await writeFile(file, output);
	console.log(`stripped ${file}`);
}

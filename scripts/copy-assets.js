const fs = require("fs");
const path = require("path");

const root = path.resolve(__dirname, "..");

for (const folder of ["posters", "actors"]) {
  const source = path.join(root, "assets", folder);
  const destination = path.join(root, "frontend", "dist", "assets", folder);

  if (!fs.existsSync(source)) continue;

  fs.mkdirSync(destination, { recursive: true });
  for (const file of fs.readdirSync(source)) {
    const from = path.join(source, file);
    if (fs.statSync(from).isFile()) {
      fs.copyFileSync(from, path.join(destination, file));
    }
  }
}

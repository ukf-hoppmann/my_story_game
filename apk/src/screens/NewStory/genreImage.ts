// The genre pictures travel inside the app (scaled down from the website's,
// each at most 60 KB). The file name is the genre's id in the catalog.
const files = import.meta.glob<string>("./genres/*.webp", { eager: true, query: "?url", import: "default" });
const images = new Map(Object.entries(files).map(([path, url]) => [path.slice("./genres/".length, -".webp".length), url]));

/** Nothing for a genre without a picture. */
export function genreImage(genre: string): string | undefined {
  return images.get(genre);
}

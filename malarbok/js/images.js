// Bildhantering i webbläsaren: krymp uppladdade foton och gör ritade sidor rent svartvita.

const MAX_SIDE = 1024;

export const toDataUrl = (img) => `data:${img.mime};base64,${img.data}`;

function loadImage(src) {
  return new Promise((resolve, reject) => {
    const img = new Image();
    img.onload = () => resolve(img);
    img.onerror = () => reject(new Error('Kunde inte läsa bilden.'));
    img.src = src;
  });
}

// Foton skalas ner till högst 1024 px och sparas som JPEG: mindre att skicka, lika bra referens.
export async function prepPhoto(file) {
  const url = URL.createObjectURL(file);
  try {
    const img = await loadImage(url);
    const scale = Math.min(1, MAX_SIDE / Math.max(img.naturalWidth, img.naturalHeight));
    const canvas = document.createElement('canvas');
    canvas.width = Math.round(img.naturalWidth * scale);
    canvas.height = Math.round(img.naturalHeight * scale);
    const ctx = canvas.getContext('2d');
    ctx.fillStyle = '#fff';
    ctx.fillRect(0, 0, canvas.width, canvas.height);
    ctx.drawImage(img, 0, 0, canvas.width, canvas.height);
    const dataUrl = canvas.toDataURL('image/jpeg', 0.85);
    return { mime: 'image/jpeg', data: dataUrl.split(',')[1] };
  } finally {
    URL.revokeObjectURL(url);
  }
}

// Ljus nivå → vit, mörk → svart, däremellan en kort övergång så att kanterna blir mjuka.
export function levels(gray, white = 190, black = 100) {
  if (gray >= white) return 255;
  if (gray <= black) return 0;
  return Math.round(((gray - black) / (white - black)) * 255);
}

// Skalar upp 2× med utjämning och tar bort grå toner och färgstick, så att linjerna
// blir skarpa och papperet vitt vid utskrift.
export async function cleanLines(raw) {
  const img = await loadImage(toDataUrl(raw));
  const canvas = document.createElement('canvas');
  canvas.width = img.naturalWidth * 2;
  canvas.height = img.naturalHeight * 2;
  const ctx = canvas.getContext('2d', { willReadFrequently: true });
  ctx.imageSmoothingEnabled = true;
  ctx.imageSmoothingQuality = 'high';
  ctx.fillStyle = '#fff';
  ctx.fillRect(0, 0, canvas.width, canvas.height);
  ctx.drawImage(img, 0, 0, canvas.width, canvas.height);
  const px = ctx.getImageData(0, 0, canvas.width, canvas.height);
  const d = px.data;
  for (let i = 0; i < d.length; i += 4) {
    const v = levels(0.299 * d[i] + 0.587 * d[i + 1] + 0.114 * d[i + 2]);
    d[i] = d[i + 1] = d[i + 2] = v;
    d[i + 3] = 255;
  }
  ctx.putImageData(px, 0, 0);
  return canvas.toDataURL('image/png');
}

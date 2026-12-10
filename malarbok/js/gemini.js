// Anrop till Gemini direkt från webbläsaren med användarens egen nyckel.
// Två steg: en textmodell planerar boken (titel, sidor, utseende per person),
// sedan ritar en bildmodell varje sida med fotona som referens.

const API = 'https://generativelanguage.googleapis.com/v1beta/models/';

export const TEXT_MODELS = ['gemini-flash-latest', 'gemini-2.5-flash'];
export const IMAGE_MODELS = ['gemini-2.5-flash-image', 'gemini-3-pro-image-preview'];

const RETRYABLE = new Set([429, 500, 503]);
const BACKOFF_MS = [4000, 12000];

export class ApiError extends Error {
  constructor(message, { status = 0, blocked = false } = {}) {
    super(message);
    this.status = status;
    this.blocked = blocked;
  }
}

const sleep = (ms, signal) => new Promise((resolve, reject) => {
  const t = setTimeout(resolve, ms);
  signal?.addEventListener('abort', () => { clearTimeout(t); reject(signal.reason); }, { once: true });
});

async function call(key, model, body, signal) {
  const res = await fetch(API + encodeURIComponent(model) + ':generateContent', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json', 'x-goog-api-key': key },
    body: JSON.stringify(body),
    signal,
  });
  const data = await res.json().catch(() => ({}));
  if (!res.ok) throw new ApiError(`${model}: ${data.error?.message || 'HTTP ' + res.status}`, { status: res.status });
  return data;
}

// Provar modellerna i tur och ordning. Överbelastning ger nya försök med väntan,
// en modell som inte finns (404) går vidare till nästa.
async function withModels(models, fn, signal) {
  let lastErr;
  for (const model of [...new Set(models.filter(Boolean))]) {
    for (let attempt = 0; ; attempt++) {
      try {
        return await fn(model);
      } catch (err) {
        if (signal?.aborted) throw err;
        lastErr = err;
        if (RETRYABLE.has(err.status) && attempt < BACKOFF_MS.length) {
          await sleep(BACKOFF_MS[attempt], signal);
          continue;
        }
        break;
      }
    }
    if (lastErr.status !== 404 && !RETRYABLE.has(lastErr.status)) throw lastErr;
  }
  throw lastErr;
}

const inline = (img) => ({ inlineData: { mimeType: img.mime, data: img.data } });

function peopleParts(people) {
  const parts = [];
  people.forEach((p, i) => {
    parts.push({ text: `Reference photo(s) of person ${i + 1}, "${p.name}"${p.note ? ` (${p.note})` : ''}:` });
    p.photos.forEach((ph) => parts.push(inline(ph)));
  });
  return parts;
}

const PLAN_SCHEMA = {
  type: 'OBJECT',
  properties: {
    title: { type: 'STRING' },
    theme: { type: 'STRING' },
    people: {
      type: 'ARRAY',
      items: {
        type: 'OBJECT',
        properties: { name: { type: 'STRING' }, appearance: { type: 'STRING' } },
        required: ['name', 'appearance'],
      },
    },
    pages: {
      type: 'ARRAY',
      items: {
        type: 'OBJECT',
        properties: { caption: { type: 'STRING' }, scene: { type: 'STRING' } },
        required: ['caption', 'scene'],
      },
    },
  },
  required: ['title', 'theme', 'people', 'pages'],
};

export function planPrompt({ people, description, pageCount }) {
  return `You plan a personal coloring book for young children (ages 3–8).

The book stars these people: ${people.map((p) => p.name + (p.note ? ` (${p.note})` : '')).join(', ')}.
The person who ordered the book wrote (Swedish): """${description}"""

Return JSON:
- title: a short, warm book title in Swedish that includes the names (max 6 words).
- theme: one English sentence describing the overall setting/theme.
- people: for each person, in the same order, "appearance": an English description for an illustrator
  based on the photos and notes: approximate age group, hair (color, length, style), glasses/beard/freckles etc,
  and typical clothing. Max 30 words. Describe only visible features, no guesses about identity.
- pages: exactly ${pageCount} pages. Each page:
  - scene: English instruction for the illustrator. Which of the people are in it (by name), what they are doing,
    and 2–4 simple background objects. One clear moment per page, each page a different activity, building a small
    gentle story from the description. Child-friendly, happy, safe.
  - caption: a short Swedish sentence printed under the picture (max 12 words), simple enough to read aloud to a child.`;
}

export async function planBook(key, { people, description, pageCount, textModel }, signal) {
  const body = {
    contents: [{ role: 'user', parts: [{ text: planPrompt({ people, description, pageCount }) }, ...peopleParts(people)] }],
    generationConfig: { responseMimeType: 'application/json', responseSchema: PLAN_SCHEMA, temperature: 0.8 },
  };
  const data = await withModels([textModel, ...TEXT_MODELS], (m) => call(key, m, body, signal), signal);
  const text = data.candidates?.[0]?.content?.parts?.map((p) => p.text || '').join('') || '';
  if (!text) throw new ApiError(blockMessage(data) || 'Tomt svar från planeringen.', { blocked: true });
  return sanitizePlan(JSON.parse(text), people, pageCount);
}

export function sanitizePlan(raw, people, pageCount) {
  const clip = (s, n) => String(s || '').replace(/\s+/g, ' ').trim().slice(0, n);
  const pages = (Array.isArray(raw?.pages) ? raw.pages : [])
    .map((p) => ({ caption: clip(p.caption, 140), scene: clip(p.scene, 800) }))
    .filter((p) => p.scene)
    .slice(0, pageCount);
  if (!pages.length) throw new ApiError('Planeringen gav inga sidor. Försök igen.');
  return {
    title: clip(raw?.title, 80) || 'Min målarbok',
    theme: clip(raw?.theme, 300),
    appearance: people.map((p, i) => clip(raw?.people?.[i]?.appearance, 300)),
    pages,
  };
}

const STYLE = `Style: a page from a simple children's coloring book. Clean black line art on a pure white background.
Thick, smooth, even outlines, all shapes closed, large open areas that are easy to color. Very few small details.
Cute, friendly cartoon look with big heads and simple faces. NO shading, NO gray, NO hatching, NO solid black fills,
NO color, NO text or letters, NO frame or border. Portrait page, full-page composition, characters large and in focus.`;

export function pagePrompt({ kind, scene, theme, people, appearance, withPhotos, withCover }) {
  const cast = people.map((p, i) => `- ${p.name}: ${appearance[i] || p.note || 'as in the photo'}`).join('\n');
  const lines = [
    STYLE,
    '',
    'Characters (draw them as cartoon versions that are still clearly recognizable — keep hair, glasses, face shape and clothing):',
    cast,
  ];
  if (withPhotos) lines.push('The reference photos are labeled with each person\'s name. Use them for likeness only, not for style.');
  if (withCover) lines.push('The last image is the cover of this same coloring book: draw every character exactly the same way as there (same faces, hair and clothes).');
  lines.push('');
  if (kind === 'cover') {
    lines.push(`Cover picture: all the characters together, smiling and waving, in a simple setting that hints at the theme: ${theme}`);
    lines.push('Keep the top fifth of the page completely empty white (a title will be printed there).');
  } else {
    lines.push(`Scene: ${scene}`);
    if (theme) lines.push(`Book theme: ${theme}`);
  }
  return lines.join('\n');
}

export async function drawPage(key, { prompt, people, withPhotos, cover, imageModel }, signal) {
  const parts = [{ text: prompt }];
  if (withPhotos) parts.push(...peopleParts(people));
  if (cover) parts.push({ text: 'Cover of this book (character reference):' }, inline(cover));
  const body = {
    contents: [{ role: 'user', parts }],
    generationConfig: { responseModalities: ['TEXT', 'IMAGE'], imageConfig: { aspectRatio: '3:4' } },
  };
  const data = await withModels([imageModel, ...IMAGE_MODELS], (m) => call(key, m, body, signal), signal);
  const img = data.candidates?.[0]?.content?.parts?.find((p) => p.inlineData?.data)?.inlineData;
  if (!img) throw new ApiError(blockMessage(data) || 'Modellen ritade ingen bild.', { blocked: true });
  return { mime: img.mimeType || 'image/png', data: img.data };
}

function blockMessage(data) {
  const reason = data.promptFeedback?.blockReason || data.candidates?.[0]?.finishReason;
  if (!reason || reason === 'STOP') return '';
  return `Stoppades av Googles filter (${reason}).`;
}

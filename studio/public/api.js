export const connection = window.studioApi ? 'Studio online' : 'Bază de date locală';
export async function api(kind, payload) {
  if (window.studioApi) return window.studioApi(kind, payload);
  const response = await fetch(
    '/api/' + kind,
    payload
      ? {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify(payload),
        }
      : {},
  );
  const data = await response.json();
  if (!response.ok) throw Error(data.error || 'Conexiune refuzată.');
  return data;
}

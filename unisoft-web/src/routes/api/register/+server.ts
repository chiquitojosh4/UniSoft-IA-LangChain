import { BACKEND_URL } from '../../../lib/server/config';
import { json } from '@sveltejs/kit';
import type { RequestHandler } from './$types';

export const POST: RequestHandler = async ({ request, fetch }) => {
  try {
    const datos = await request.json();
    const respuesta = await fetch(`${BACKEND_URL}/auth/register`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(datos)
    });
    return json(await respuesta.json(), { status: respuesta.status });
  } catch {
    return json({ detail: 'No se pudo conectar con el servidor.' }, { status: 502 });
  }
};

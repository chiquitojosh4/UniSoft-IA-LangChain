import { BACKEND_URL } from '../../../lib/server/config';
import { json } from '@sveltejs/kit';
import type { RequestHandler } from './$types';


export const POST: RequestHandler = async ({ request, fetch }) => {
  try {
    const datos = await request.json();
    const mensaje = String(datos.mensaje ?? '').trim();
    const sesion = String(datos.session_id ?? '').trim();
    const autorizacion = request.headers.get('Authorization');
    if (!autorizacion?.startsWith('Bearer ')) {
      return json({ error: 'Debes iniciar sesión.' }, { status: 401 });
    }
    if (!mensaje) {
      return json({ error: 'Debes escribir una pregunta.' }, { status: 400 });
    }
    const formulario = new FormData();
    formulario.append('message', mensaje);
    formulario.append('stream', 'true');
    if (sesion) formulario.append('session_id', sesion);
    const respuesta = await fetch(`${BACKEND_URL}/agents/unisoft-ia/runs`, {
      method: 'POST', headers: { Authorization: autorizacion }, body: formulario
    });
    if (!respuesta.ok || !respuesta.body) {
      const detalle = await respuesta.json().catch(() => ({}));
      return json({ error: typeof detalle.detail === 'string' ? detalle.detail : `Error del backend (${respuesta.status}).` },
        { status: [400, 401, 403, 404, 409].includes(respuesta.status) ? respuesta.status : 502 });
    }
    if (!respuesta.headers.get('content-type')?.includes('text/event-stream')) {
      return json({ error: 'El backend no devolvió eventos SSE.' }, { status: 502 });
    }
    return new Response(respuesta.body, { headers: {
      'Content-Type': 'text/event-stream; charset=utf-8',
      'Cache-Control': 'no-cache, no-transform', 'X-Accel-Buffering': 'no'
    }});
  } catch (error) {
    console.error('Error de conexión con LangChain:', error);
    return json({ error: 'No se pudo conectar con el backend de UniSoft IA.' }, { status: 502 });
  }
};

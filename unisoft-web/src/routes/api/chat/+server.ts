
import { json } from '@sveltejs/kit';
import type { RequestHandler } from './$types';

const AGNO_URL = 'http://127.0.0.1:7777';

export const POST: RequestHandler = async ({ request, fetch }) => {
  try {
    const datos = await request.json();

    const mensaje = String(datos.mensaje ?? '').trim();
    const sesion = String(datos.session_id ?? '').trim();

    // Recibir el token desde el encabezado
    const autorizacion = request.headers.get('Authorization');

    if (!autorizacion?.startsWith('Bearer ')) {
      return json(
        { error: 'Debes iniciar sesión para utilizar UniSoft IA.' },
        { status: 401 }
      );
    }

    if (!mensaje) {
      return json(
        { error: 'Debes escribir una pregunta.' },
        { status: 400 }
      );
    }

    const formulario = new FormData();

    formulario.append('message', mensaje);
    formulario.append('stream', 'true');
    formulario.append('user_id', 'estudiante1');

    if (sesion) {
      formulario.append('session_id', sesion);
    }

    const respuesta = await fetch(
      `${AGNO_URL}/agents/unisoft-ia/runs`,
      {
        method: 'POST',
        headers: {
          Authorization: autorizacion
        },
        body: formulario
      }
    );

    if (!respuesta.ok || !respuesta.body) {
      return json(
        {
          error: `No se pudo iniciar la respuesta de Agno (${respuesta.status}).`
        },
        { status: respuesta.status === 401 ? 401 : 502 }
      );
    }

    return new Response(respuesta.body, {
      status: 200,
      headers: {
        'Content-Type': 'text/event-stream; charset=utf-8',
        'Cache-Control': 'no-cache, no-transform',
        'X-Accel-Buffering': 'no'
      }
    });
  } catch (error) {
    console.error('Error de conexión con Agno:', error);

    return json(
      {
        error: 'No se pudo conectar con el backend de UniSoft IA.'
      },
      { status: 500 }
    );
  }
};

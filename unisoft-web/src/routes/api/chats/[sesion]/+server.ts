
import { json } from '@sveltejs/kit';
import type { RequestHandler } from './$types';

const AGNO_URL = 'http://127.0.0.1:7777';

export const GET: RequestHandler = async ({
  request,
  params,
  fetch
}) => {
  try {
    const autorizacion = request.headers.get('Authorization');

    if (!autorizacion?.startsWith('Bearer ')) {
      return json(
        { error: 'Debes iniciar sesión.' },
        { status: 401 }
      );
    }

    const sesion = params.sesion;

    if (!sesion) {
      return json(
        { error: 'Identificador de conversación inválido.' },
        { status: 400 }
      );
    }

    const respuesta = await fetch(
      `${AGNO_URL}/chats/${encodeURIComponent(sesion)}`,
      {
        method: 'GET',
        headers: {
          Authorization: autorizacion
        }
      }
    );

    const datos = await respuesta.json();

    return json(datos, {
      status: respuesta.status,
      headers: {
        'Cache-Control': 'no-store'
      }
    });

  } catch (error) {
    console.error('Error al recuperar la conversación:', error);

    return json(
      { error: 'No se pudo recuperar la conversación.' },
      { status: 500 }
    );
  }
};


export const DELETE: RequestHandler = async ({
  request,
  params,
  fetch
}) => {
  try {
    const autorizacion = request.headers.get('Authorization');

    if (!autorizacion?.startsWith('Bearer ')) {
      return json(
        { error: 'Debes iniciar sesión.' },
        { status: 401 }
      );
    }

    const sesion = params.sesion;

    if (!sesion) {
      return json(
        { error: 'Identificador de conversación inválido.' },
        { status: 400 }
      );
    }

    const respuesta = await fetch(
      `${AGNO_URL}/chats/${encodeURIComponent(sesion)}`,
      {
        method: 'DELETE',
        headers: {
          Authorization: autorizacion
        }
      }
    );

    const datos = await respuesta.json();

    return json(datos, {
      status: respuesta.status,
      headers: {
        'Cache-Control': 'no-store'
      }
    });

  } catch (error) {
    console.error('Error al eliminar la conversación:', error);

    return json(
      { error: 'No se pudo eliminar la conversación.' },
      { status: 500 }
    );
  }
};

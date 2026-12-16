import { BACKEND_URL } from '../../../../lib/server/config';
import { json } from '@sveltejs/kit';
import type { RequestHandler } from './$types';


export const POST: RequestHandler = async ({ request, fetch }) => {
  const autorizacion = request.headers.get('Authorization');

  if (!autorizacion?.startsWith('Bearer ')) {
    return json(
      { error: 'Debes iniciar sesión para subir archivos.' },
      { status: 401 }
    );
  }

  try {
    const formulario = await request.formData();
    const archivo = formulario.get('archivo');

    if (!(archivo instanceof File)) {
      return json(
        { error: 'Debes seleccionar un archivo.' },
        { status: 400 }
      );
    }

    const respuesta = await fetch(`${BACKEND_URL}/archivos/subir`, {
      method: 'POST',
      headers: {
        Authorization: autorizacion
      },
      body: formulario
    });

    const datos = await respuesta.json();

    if (!respuesta.ok) {
      return json(
        { error: datos.detail ?? 'No se pudo subir el archivo.' },
        { status: respuesta.status }
      );
    }

    return json(datos);
  } catch (error) {
    console.error('Error al subir archivo:', error);

    return json(
      { error: 'No se pudo conectar con el backend de UniSoft.' },
      { status: 502 }
    );
  }
};

# Cómo se usa Respaldo iPhone

Esta misma guía está dentro de la app, en **Cómo se usa**.

- [Respaldar el iPhone](#respaldar-el-iphone)
- [Clasificar fotos](#clasificar-fotos)
- [Chats de WhatsApp](#chats-de-whatsapp)
- [Subir a OneDrive](#subir-a-onedrive)
- [Liberar el iPhone](#liberar-el-iphone)

## Respaldar el iPhone

Tus fotos y videos pasan al disco, en carpetas por año y mes.

![Respaldar el iPhone](../iphone_photo_backup/guia/respaldar.jpg)

1. Conecta el iPhone con su cable y desbloquéalo. Si pregunta, toca **Confiar** y escribe tu código.
2. Conecta un disco externo a la Mac.
3. En **Fotos del iPhone** toca **Copiar** y luego **Revisar qué falta**.
4. Revisa el resumen y confirma. Cada archivo se compara con el original al terminar.

> La primera vez, macOS pide permiso para leer el disco: toca **Permitir**. La próxima copia solo lleva lo nuevo.

## Clasificar fotos

Pasa cada grupo de fotos a su tema, por ejemplo Viajes › 2024 › Playa.

![Clasificar fotos](../iphone_photo_backup/guia/clasificar.jpg)

1. Toca **Clasificar** y elige una carpeta.
2. Mira el grupo. Si va completo a un tema, haz clic en el tema de la derecha y elige si queda junto con las de su año o en su propia carpeta.
3. Para mover solo algunas, haz clic en ellas primero. Con mayúsculas eliges un tramo.
4. Pasa el cursor sobre un video para verlo en grande y con audio.
5. Lo que ya no quieras va a **Por borrar**. Se elimina cuando tocas **Vaciar**.

> Teclas: `1`–`9` tema · `⌫` por borrar · `←` `→` grupo · espacio amplía · `⌘Z` deshace · `⇧⌘Z` rehace.

## Chats de WhatsApp

Las fotos de tus chats se clasifican igual que las demás.

![Chats de WhatsApp](../iphone_photo_backup/guia/chats.jpg)

1. En WhatsApp abre el chat, toca su nombre y elige **Exportar chat**, con todos los archivos.
2. Mándalo a tu Mac con AirDrop o guárdalo en Archivos.
3. En la Mac, haz doble clic en el archivo .zip para abrirlo.
4. Crea una carpeta **Chats** en tu disco y arrastra ahí la del chat. Los grupos van en **Chats › Grupos**.
5. Abre **Clasificar**: el chat aparece en la lista.

> Al clasificar se mueven las fotos y los videos. El texto y los audios se quedan en la carpeta del chat.

## Subir a OneDrive

Una segunda copia en la nube, directo desde el disco.

![Subir a OneDrive](../iphone_photo_backup/guia/onedrive.jpg)

1. Toca **Conectar OneDrive** e inicia sesión en el navegador con tu cuenta personal. Microsoft pide el permiso a nombre de **rclone**, el programa que hace la subida.
2. Toca **Elegir carpetas** y marca lo que quieres subir, por ejemplo **Fotos**.
3. Toca **Subir** y deja la Mac encendida con el disco conectado.
4. Al terminar, cada archivo se compara con el de la nube.

> Conviene clasificar primero: si mueves carpetas después de subirlas, se suben otra vez en su lugar nuevo.

## Liberar el iPhone

Con dos copias verificadas, recuperas espacio en el teléfono.

![Liberar el iPhone](../iphone_photo_backup/guia/liberar.jpg)

1. Ten tus fotos en dos lugares: el disco y OneDrive, u otro disco.
2. Haz una copia nueva y toca **Abrir reporte**: lista lo respaldado, de lo más pesado a lo más ligero.
3. En el iPhone, abre Fotos y borra lo que ya está en el reporte.
4. En Fotos, baja a **Utilidades** › **Eliminado**, toca **Más** y **Eliminar todo**. En ese momento se libera el espacio.

> Si usas Fotos en iCloud, lo que borras en el iPhone también se borra en iCloud y en tus otros dispositivos.

## Dudas frecuentes

**La app no ve mi iPhone.** Desbloquéalo, revisa que hayas tocado **Confiar** y prueba con otro cable: algunos solo cargan.

**La app no ve mi disco.** Ábrelo en Finder. Si tiene contraseña o huella, desbloquéalo primero. Revisa el permiso en
Ajustes del Sistema › Privacidad y seguridad › Archivos y carpetas › Respaldo iPhone.

**Moví fotos por error.** Toca **Deshacer**, arriba a la derecha. Debajo del botón dice cuál fue el último cambio. Si lo hiciste en otra
carpeta u otro día, la app te pregunta antes. **Rehacer** lo vuelve a poner como estaba.

**¿Dónde quedan mis fotos?** En tu disco, en la carpeta `Fotos`. Son archivos normales: los abres con Finder en cualquier Mac.

**¿Qué permiso le doy a OneDrive?** Ver y guardar archivos en tu cuenta. El permiso se guarda en tu Mac, en la configuración de
[rclone](https://rclone.org/onedrive/), y las fotos van directo de tu disco a Microsoft. Lo quitas cuando quieras en
[tu cuenta de Microsoft](https://account.live.com/consent/Manage).

**¿Cuánto cuesta?** La app es gratis. El espacio de OneDrive es el de tu propia cuenta.

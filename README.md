# ERPNext Custom

Aplicación personalizada de Frappe para extender ERPNext sin modificar los
archivos del núcleo. Aquí puedes añadir hooks, DocTypes, informes y lógica de
negocio propia.

## Requisitos

- Un entorno Bench con Frappe y ERPNext instalados.
- Acceso al directorio `apps` de ese Bench.

## Instalación

El nombre técnico de la aplicación es `erpnext_custom` (con guion bajo), igual
que el paquete Python. No uses `erpnext-custom` (con guion medio), que puede
ser el nombre del repositorio, porque Frappe intenta importar ese valor como un
módulo.

Coloca este proyecto como `apps/erpnext_custom` dentro de tu Bench y asegúrate
de que esté instalado/preparado en ese Bench. Desde el directorio del Bench,
ejecuta:

```bash
bench setup requirements
bench --site ecf.gutitravel.com.do install-app erpnext_custom
bench --site ecf.gutitravel.com.do migrate
```

Para otro sitio, reemplaza `ecf.gutitravel.com.do` por el nombre configurado en
Bench. En un entorno de desarrollo, inicia o reinicia Bench después de instalar
la app.

Al instalar `erpnext_custom` en un sitio existente, el hook de instalación
habilita su scheduler. Si creas un sitio nuevo con `bench new-site`, Bench
restaura al finalizar el estado inicial del scheduler (deshabilitado); después
de que termine ese comando, habilítalo y compruébalo con:

```bash
bench --site <sitio> scheduler enable
bench --site <sitio> scheduler status
```

## Personalización

- Registra eventos de documentos y otros hooks en `erpnext_custom/hooks.py`.
- Añade DocTypes y código de servidor bajo el paquete `erpnext_custom`.
- Mantén las personalizaciones en esta app para que sean versionables y no se
  pierdan al actualizar Frappe o ERPNext.

## Existencias en artículos

La app agrega al DocType `Item` el campo de solo lectura `Cantidad disponible`.
Muestra la suma de `Bin.actual_qty` en todos los almacenes, es decir, la
existencia física actual y no la cantidad proyectada. La app sincroniza el
valor guardado al instalarse o migrarse y después de confirmar movimientos de
inventario. La ficha y la lista de artículos se actualizan en tiempo real cuando
se envían o cancelan los documentos de inventario compatibles con ERPNext.
El listado también muestra el campo de solo lectura `Precio de venta`, calculado
desde la lista de precios de venta predeterminada y actualizado al cambiar sus
precios o la lista configurada.

## Consulta de partidas arancelarias

En la ficha de `Item`, el botón **Consultar partida DGA** busca por código
arancelario o descripción en [SIREVUCE](https://sirevuce.aduanas.gob.do/Home/Report).
El campo `Material o composición para búsqueda` permite guardar datos técnicos
que ayuden a formular la consulta. La búsqueda devuelve coincidencias para que
el usuario elija la que corresponda al material, composición y uso del producto;
al seleccionar una, muestra y carga en el formulario el gravamen, ITBIS, ISC
específico e ISC ad valorem publicados por la DGA. Guarda el artículo para
persistir los datos.

Las tasas se guardan tal como las publica SIREVUCE, sin estimar un total ni
interpretar los importes de ISC específico como porcentajes. La consulta de la
DGA es informativa y no sustituye una resolución anticipada vinculante de
clasificación ni la confirmación de un agente aduanal. Si el servidor de Frappe
no puede acceder al portal SIREVUCE por HTTPS, el diálogo ofrece un enlace a la
consulta oficial y permite transcribir los valores tras confirmarlos allí. La
captura manual queda identificada como no verificada por el servidor.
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
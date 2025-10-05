# API de consulta de cédulas INS

Esta es una API construida en **Flask** que permite consultar información básica de clientes a partir de su número de cédula en el servicio web del **Instituto Nacional de Seguros (INS) - Costa Rica**.

## Requisitos previos

* [Python 3.8 o superior](https://www.python.org/downloads/)
* [pip](https://pip.pypa.io/en/stable/installation/) (gestor de paquetes de Python)

## Instalación

1. Clonar este repositorio o descargar los archivos.
2. Instalar las dependencias con:

   ```bash
   pip install -r requirements.txt
   ```

## Ejecución

Para iniciar la API en modo local, ejecute:

```bash
python app.py
```

La API quedará disponible en:

```
http://localhost:5000
```

## Endpoints disponibles

### **1. Consulta por cédula**

* **Ruta:** `/cedula/<cedula>`
* **Método:** `GET`
* **Descripción:** Devuelve información asociada a la cédula consultada.

**Ejemplo de uso con curl:**

```bash
curl http://localhost:5000/cedula/303300492
```

**Ejemplo de respuesta:**

```json
{
  "success": true,
  "data": {
    "cedula": "303300492",
    "nombre": "MARIA",
    "segundo_nombre": "ELENA",
    "primer_apellido": "ROJAS",
    "segundo_apellido": "GARCIA",
    "nombre_completo": "ROJAS GARCIA MARIA ELENA",
    "fecha_nacimiento": "15/08/1985",
    "edad": "38",
    "genero": "F",
    "nacionalidad": "CRI",
    "codigo_mensaje": "002",
    "mensaje": "Cliente existe"
  },
  "timestamp": "Mon, 01 Jan 2024 10:00:00 GMT"
}
```

### **2. Health check**

* **Ruta:** `/health`
* **Método:** `GET`
* **Descripción:** Permite verificar el estado de la API y la conectividad con el servicio externo.

Ejemplo:

```
http://localhost:5000/health
```

## Notas

* Esta API utiliza endpoints públicos del INS.
* El uso debe limitarse a fines educativos o de integración autorizada.
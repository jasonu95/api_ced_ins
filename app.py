import base64
import requests
import json
from urllib.parse import unquote
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry
from flask import Flask, jsonify, request

# Configuración
URL_FORM = "https://cotiza.ins-cr.com/frmDatosIncluir.aspx?id=09752a69-b842-43ec-8caf-6f9724b1679d&P=1875"
URL_XHR  = "https://cotiza.ins-cr.com/frmDatosIncluir.aspx/CargarDatosClienteBUC"

app = Flask(__name__)

class INSClient:
    def __init__(self):
        self.session = None
        self._init_session()
    
    def _init_session(self):
        """Inicializa la sesión con retry logic"""
        self.session = requests.Session()
        retries = Retry(
            total=3,
            backoff_factor=0.5,
            status_forcelist=(500, 502, 503, 504),
            allowed_methods=['GET', 'POST']
        )
        self.session.mount("https://", HTTPAdapter(max_retries=retries))
        self.session.headers.update({
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            "Accept": "application/json, text/javascript, */*; q=0.01",
            "Accept-Language": "es-CR,es;q=0.9,en;q=0.8",
            "Accept-Encoding": "gzip, deflate, br",
        })
    
    def decodificar_respuesta(self, respuesta_codificada):
        """Decodifica la respuesta del INS"""
        try:
            resp = respuesta_codificada.replace('ñ', 'C').replace(';', 'A').replace('&', '2')
            decoded_bytes = base64.b64decode(resp)
            decoded_str = decoded_bytes.decode('utf-8')
            return json.loads(decoded_str)
        except Exception as e:
            raise ValueError(f"Error decodificando respuesta: {e}")
    
    def consultar_cliente(self, identificacion: str):
        """Consulta los datos del cliente por cédula"""
        try:
            # 1) GET inicial para obtener cookies de sesión
            r0 = self.session.get(URL_FORM, timeout=15)
            r0.raise_for_status()
            
            # 2) Preparar headers para el POST
            headers_post = {
                "Content-Type": "application/json; charset=UTF-8",
                "X-Requested-With": "XMLHttpRequest",
                "Origin": "https://cotiza.ins-cr.com",
                "Referer": URL_FORM,
            }
            
            # 3) Payload de la consulta
            payload = {
                "requestBUC": {
                    "CodTipoIdentificacion": "0",
                    "Identificacion": identificacion
                },
                "fechaDesde": "",
                "tipoConsulta": "C"
            }
            
            # 4) Realizar consulta
            r = self.session.post(
                URL_XHR, 
                headers=headers_post, 
                data=json.dumps(payload), 
                timeout=20
            )
            r.raise_for_status()
            
            # 5) Procesar respuesta
            outer = r.json()
            inner = self.decodificar_respuesta(outer["d"])
            
            # Normalizar estructura (por si es lista)
            if isinstance(inner, list) and inner:
                inner = inner[0]
            
            # 6) Extraer datos del cliente
            cliente_buc = inner.get('ClienteBUC', {})
            
            return {
                "success": True,
                "data": {
                    "cedula": identificacion,
                    "nombre": cliente_buc.get('Nombre'),
                    "segundo_nombre": cliente_buc.get('SegundoNombre'),
                    "primer_apellido": cliente_buc.get('PrimerApellido'),
                    "segundo_apellido": cliente_buc.get('SegundoApellido'),
                    "nombre_completo": cliente_buc.get('NombreCompleto'),
                    "fecha_nacimiento": cliente_buc.get('FechaNacimiento'),
                    "edad": cliente_buc.get('Edad'),
                    "genero": cliente_buc.get('Genero'),
                    "nacionalidad": cliente_buc.get('Nacionalidad'),
                    "codigo_mensaje": cliente_buc.get('CodMensaje'),
                    "mensaje": cliente_buc.get('Mensaje')
                },
                "timestamp": r.headers.get('Date')
            }
            
        except requests.exceptions.RequestException as e:
            return {
                "success": False,
                "error": f"Error de conexión: {str(e)}",
                "cedula": identificacion
            }
        except ValueError as e:
            return {
                "success": False,
                "error": f"Error procesando datos: {str(e)}",
                "cedula": identificacion
            }
        except Exception as e:
            return {
                "success": False,
                "error": f"Error inesperado: {str(e)}",
                "cedula": identificacion
            }

# Instancia global del cliente INS
ins_client = INSClient()

# Endpoints de la API
@app.route('/')
def home():
    return jsonify({
        "message": "API de consulta de cédulas - INS Costa Rica",
        "version": "1.0",
        "endpoints": {
            "consultar_cedula": "/cedula/<numero_cedula>",
            "health_check": "/health"
        }
    })

@app.route('/cedula/<cedula>')
def consultar_cedula(cedula):
    """Endpoint para consultar por cédula"""
    # Validar formato básico de cédula
    if not cedula.isdigit() or len(cedula) < 8 or len(cedula) > 12:
        return jsonify({
            "success": False,
            "error": "Formato de cédula inválido. Debe contener solo números (8-12 dígitos)",
            "cedula": cedula
        }), 400
    
    # Realizar consulta
    resultado = ins_client.consultar_cliente(cedula)
    
    # Devolver respuesta con código HTTP apropiado
    status_code = 200 if resultado["success"] else 400
    return jsonify(resultado), status_code

@app.route('/cedula/')
def consultar_cedula_param():
    """Endpoint alternativo usando query parameter"""
    cedula = request.args.get('numero')
    if not cedula:
        return jsonify({
            "success": False,
            "error": "Parámetro 'numero' requerido"
        }), 400
    
    return consultar_cedula(cedula)

@app.route('/health')
def health_check():
    """Endpoint para verificar estado del servicio"""
    try:
        # Test simple de conectividad
        test_result = ins_client.consultar_cliente("101110111")  # Cédula que probablemente no exista
        return jsonify({
            "status": "healthy",
            "api_connectivity": True,
            "test_consult": test_result.get("success", False)
        })
    except Exception as e:
        return jsonify({
            "status": "degraded",
            "api_connectivity": False,
            "error": str(e)
        }), 500

# Manejo de errores
@app.errorhandler(404)
def not_found(error):
    return jsonify({
        "success": False,
        "error": "Endpoint no encontrado"
    }), 404

@app.errorhandler(500)
def internal_error(error):
    return jsonify({
        "success": False,
        "error": "Error interno del servidor"
    }), 500

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=False)
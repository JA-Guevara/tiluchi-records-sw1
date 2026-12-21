"""Servidor de modelos de IA local.

Carga modelos de audio, rostros, imagen y video y los expone por HTTP, igual que Ollama
lo hace con los modelos de lenguaje. No conoce a quién lo consume: recibe archivos y
parámetros técnicos, ejecuta el modelo y devuelve el resultado.
"""

__version__ = "2.0.0"

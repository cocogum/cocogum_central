from django.utils import timezone
from django.views.generic import TemplateView
from django.conf import settings
from django.http import HttpResponse

# Lista de objetivos detallados
OBJECTIVES_DATA = {
    "normas-naturales": {
        "title": "Obedecer las Normas Naturales",
        "subtitle": "El sol sale todos los días para todos",
        "content": {
            "intro": "La naturaleza no conoce de fronteras, propiedades privadas ni sistemas económicos artificiales. Opera bajo principios universales que han mantenido la vida en la Tierra durante millones de años. Nuestro primer y más fundamental objetivo es alinear todas nuestras actividades con estas normas naturales.",
            "principles": [
                {"title": "Ciclos regenerativos", "desc": "Todo en la naturaleza es cíclico. Los nutrientes se reciclan, las estaciones se repiten, los ecosistemas se regeneran. Nuestras actividades económicas deben seguir este patrón."},
                {"title": "Energía solar como base", "desc": "Toda la energía de la Tierra proviene del sol. Las plantas capturan esta energía, los animales la consumen, y nosotros podemos aprovecharla de manera inteligente y sostenible."},
                {"title": "Diversidad como fortaleza", "desc": "Los ecosistemas más diversos son los más resilientes. Promovemos la diversidad en cultivos, actividades económicas y formas de organización comunitaria."},
                {"title": "Cooperación sobre competencia", "desc": "En la naturaleza, la cooperación es más común que la competencia. Los bosques, los océanos, funcionan como sistemas cooperativos donde cada elemento aporta al conjunto."}
            ],
            "examples": [
                "Agricultura regenerativa que mejora el suelo en lugar de agotarlo",
                "Sistemas de producción que imitan los ciclos naturales de crecimiento y descanso",
                "Aprovechamiento de energías renovables distribuidas en las comunidades",
                "Gestión del agua siguiendo los ciclos naturales de lluvia y filtración"
            ]
        }
    },
    "comunidad-ecosistemas": {
        "title": "La Comunidad es Parte de los Ecosistemas",
        "subtitle": "Somos naturaleza, no estamos separados de ella",
        "content": {
            "intro": "Las comunidades humanas no son elementos externos que explotan los ecosistemas, sino componentes integrales que pueden contribuir a su salud y regeneración. Reconocemos que somos parte de la naturaleza y que nuestro bienestar está directamente vinculado al bienestar del ecosistema.",
            "principles": [
                {"title": "Integración territorial", "desc": "Las comunidades se organizan respetando los límites naturales: cuencas hidrográficas, biomas, corredores ecológicos."},
                {"title": "Funciones ecológicas", "desc": "Cada comunidad asume responsabilidades específicas en el mantenimiento del ecosistema local."},
                {"title": "Reciprocidad natural", "desc": "Por cada recurso que tomamos del ecosistema, devolvemos algo que lo enriquezca."},
                {"title": "Conocimiento ancestral", "desc": "Valoramos y recuperamos el conocimiento tradicional sobre convivencia con los ecosistemas."}
            ]
        }
    },
    "areas-actividad": {
        "title": "Áreas de Actividad Humana",
        "subtitle": "Cada espacio tiene su propósito específico",
        "content": {
            "intro": "Organizamos el territorio en áreas especializadas que optimizan tanto la actividad humana como la conservación de los ecosistemas. Esta zonificación inteligente permite la máxima productividad con el mínimo impacto ambiental.",
            "principles": [
                {"title": "Zonificación ecológica", "desc": "Definimos áreas de conservación, producción, residencia y actividad industrial basadas en las características naturales del territorio."},
                {"title": "Corredores biológicos", "desc": "Mantenemos conexiones naturales entre diferentes áreas para permitir el flujo de especies y recursos."},
                {"title": "Usos múltiples", "desc": "Cada área puede tener varios usos compatibles que se complementen entre sí."},
                {"title": "Adaptabilidad temporal", "desc": "Las áreas pueden cambiar de función según ciclos naturales y necesidades comunitarias."}
            ]
        }
    },
    "integracion-solucion": {
        "title": "Integración como Solución",
        "subtitle": "Juntos somos más fuertes que la suma de las partes",
        "content": {
            "intro": "Los desafíos complejos requieren soluciones integrales. En lugar de trabajar aisladamente, integramos conocimientos, recursos, tecnologías y esfuerzos humanos para crear soluciones que ninguna persona o comunidad podría lograr por sí sola.",
            "principles": [
                {"title": "Sinergia colaborativa", "desc": "Cuando diferentes actores se integran, el resultado es superior a la suma de sus contribuciones individuales."},
                {"title": "Complementariedad", "desc": "Cada participante aporta lo que sabe hacer mejor y recibe lo que necesita de otros."},
                {"title": "Redes distribuidas", "desc": "Creamos redes resilientes donde no hay puntos únicos de falla."},
                {"title": "Aprendizaje colectivo", "desc": "El conocimiento se comparte y se enriquece continuamente a través de la colaboración."}
            ]
        }
    },
    "produccion-resultados": {
        "title": "Producción por Resultados",
        "subtitle": "Medimos el éxito por el bienestar que generamos",
        "content": {
            "intro": "Cambiamos el enfoque de producir por producir hacia producir por los resultados concretos que mejoran la vida de las comunidades y los ecosistemas. Cada actividad productiva debe justificarse por su contribución al bienestar colectivo.",
            "principles": [
                {"title": "Métricas de bienestar", "desc": "Medimos éxito por salud ecosistémica, bienestar comunitario y sostenibilidad a largo plazo."},
                {"title": "Eficiencia regenerativa", "desc": "Producimos más con menos recursos, mientras regeneramos los sistemas naturales."},
                {"title": "Valor agregado local", "desc": "Procesamos y agregamos valor a los recursos en las mismas comunidades que los generan."},
                {"title": "Circularidad económica", "desc": "Los desechos de una actividad se convierten en insumos de otra."}
            ]
        }
    },
    "unidades-multiples": {
        "title": "Unidades Múltiples",
        "subtitle": "Diversidad organizada para la eficiencia colectiva",
        "content": {
            "intro": "Organizamos la actividad económica y social en unidades especializadas que se complementan y apoyan mutuamente. Como un ecosistema natural, cada unidad tiene su función específica pero todas contribuyen al funcionamiento del conjunto.",
            "principles": [
                {"title": "Especialización funcional", "desc": "Cada unidad se especializa en lo que puede hacer mejor, desarrollando expertise profunda."},
                {"title": "Autonomía operativa", "desc": "Las unidades tienen libertad para innovar y adaptarse a sus circunstancias específicas."},
                {"title": "Interdependencia saludable", "desc": "Las unidades se necesitan mutuamente pero no dependen de una sola fuente."},
                {"title": "Escalabilidad modular", "desc": "El sistema puede crecer agregando más unidades o expandiendo las existentes."}
            ]
        }
    },
    "valores-virtuales": {
        "title": "Valores Virtuales",
        "subtitle": "Representación digital de valor real",
        "content": {
            "intro": "Creamos sistemas de valor que representan digitalmente contribuciones reales al bienestar colectivo y la salud ecosistémica. Estos valores virtuales permiten intercambios justos y transparentes entre participantes del ecosistema global.",
            "principles": [
                {"title": "Respaldo en valor real", "desc": "Cada valor virtual está respaldado por contribuciones concretas: trabajo, recursos, conocimiento o mejoras ecosistémicas."},
                {"title": "Transparencia total", "desc": "Todos los intercambios son públicos y auditables por cualquier miembro de la comunidad."},
                {"title": "Distribución equitativa", "desc": "Los valores se distribuyen según la contribución real de cada participante al bienestar colectivo."},
                {"title": "Sostenibilidad temporal", "desc": "El sistema está diseñado para perdurar y beneficiar a las futuras generaciones."}
            ]
        }
    },
    "organizacion-jerarquica": {
        "title": "Organización Jerárquica Empresarial",
        "subtitle": "Estructura clara para la máxima eficiencia",
        "content": {
            "intro": "Establecemos estructuras organizacionales claras y eficientes que respetan los roles, maximizan la productividad y aseguran que cada persona pueda contribuir desde su posición específica. La jerarquía no significa desigualdad, sino especialización y coordinación efectiva.",
            "principles": [
                {"title": "Roles definidos claramente", "desc": "Cada posición tiene responsabilidades específicas y líneas de autoridad bien establecidas."},
                {"title": "Liderazgo distribuido", "desc": "El liderazgo se ejercita en diferentes niveles según la experiencia y especialización."},
                {"title": "Comunicación fluida", "desc": "Los canales de comunicación entre niveles son claros y bidireccionales."},
                {"title": "Movilidad meritoria", "desc": "Las personas pueden ascender en la estructura según su desempeño y contribución."}
            ]
        }
    },
    "equidad-integral": {
        "title": "Equidad Social, Técnica y Económica",
        "subtitle": "Oportunidades justas para todos los participantes",
        "content": {
            "intro": "Garantizamos que todos los participantes del ecosistema tengan acceso equitativo a oportunidades sociales, conocimiento técnico y beneficios económicos. La equidad no significa igualdad absoluta, sino oportunidades justas según las capacidades y contribuciones de cada persona.",
            "principles": [
                {"title": "Acceso universal al conocimiento", "desc": "Toda persona tiene derecho a acceder a la formación técnica y al conocimiento necesario para participar plenamente."},
                {"title": "Distribución proporcional", "desc": "Los beneficios económicos se distribuyen proporcionalmente a la contribución real de cada participante."},
                {"title": "Inclusión social activa", "desc": "Todas las voces son escuchadas en las decisiones que afectan a la comunidad."},
                {"title": "Igualdad de oportunidades", "desc": "Independientemente del origen, todos tienen las mismas posibilidades de participar y prosperar."}
            ]
        }
    },
    "estructura-apoyo": {
        "title": "Estructura de apoyo",
        "subtitle": "Sistema integral que sostiene todo el ecosistema",
        "content": {
            "intro": "Desarrollamos una estructura robusta de apoyo que garantiza el funcionamiento eficiente, sostenible y escalable de todo el ecosistema COCOGUM. Esta estructura proporciona los cimientos necesarios para que todas las unidades y participantes puedan operar de manera coordinada y exitosa.",
            "principles": [
                {"title": "Soporte técnico integral", "desc": "Infraestructura tecnológica, sistemas de información y herramientas digitales que facilitan la operación de todas las unidades."},
                {"title": "Formación y capacitación continua", "desc": "Programas de desarrollo de capacidades para todos los participantes en sus diferentes roles y niveles de responsabilidad."},
                {"title": "Asesoría especializada", "desc": "Apoyo experto en áreas clave como finanzas, producción, comercialización, legal y desarrollo organizacional."},
                {"title": "Red de comunicación efectiva", "desc": "Canales y protocolos de comunicación que aseguran la coordinación entre todas las partes del ecosistema."}
            ]
        }
    }
}

# Lista de características de la plataforma
PLATFORM_FEATURES_DATA = {
    "identidad": {
        "title": "Identidad única y verificable",
        "subtitle": "Cada participante es reconocido de forma única en el ecosistema",
        "content": {
            "intro": "Implementamos un sistema robusto de identidad digital que garantiza que cada participante del ecosistema COCOGUM tenga una identidad única, verificable y segura. Esta identidad es la base para todas las interacciones y transacciones dentro de la plataforma.",
            "principles": [
                {"title": "Identificación única", "desc": "Cada persona, familia (EFAM), comunidad (EMIL) y municipio (EMPRODEM) tiene un identificador único e irrepetible en el sistema."},
                {"title": "Verificación biométrica", "desc": "Utilizamos tecnologías de verificación biométrica para asegurar la autenticidad de cada identidad."},
                {"title": "Historial inmutable", "desc": "Todas las acciones y transacciones quedan registradas de forma permanente y verificable."},
                {"title": "Privacidad protegida", "desc": "Los datos personales están encriptados y solo son accesibles por el propietario y entidades autorizadas."}
            ]
        }
    },
    "certificacion": {
        "title": "Verificación y certificación para los Valores Virtuales",
        "subtitle": "Garantizamos la autenticidad y respaldo de cada valor virtual",
        "content": {
            "intro": "Desarrollamos un sistema integral de certificación que garantiza que cada Valor Virtual emitido en el ecosistema COCOGUM esté respaldado por contribuciones reales y verificables. Este sistema asegura la confianza y estabilidad del intercambio económico.",
            "principles": [
                {"title": "Respaldo real verificable", "desc": "Cada valor virtual está respaldado por trabajo realizado, recursos aportados o mejoras ecosistémicas documentadas."},
                {"title": "Auditoría transparente", "desc": "Todos los procesos de certificación son públicos y auditables por cualquier participante del ecosistema."},
                {"title": "Validación comunitaria", "desc": "La comunidad participa activamente en la validación y certificación de los valores virtuales."},
                {"title": "Trazabilidad completa", "desc": "Cada valor virtual puede ser rastreado desde su creación hasta su uso final."}
            ]
        }
    },
    "validacion": {
        "title": "Certificación y verificación de entidades y actividades",
        "subtitle": "Todas las entidades y actividades son verificadas y certificadas",
        "content": {
            "intro": "Establecemos procesos rigurosos de validación para todas las entidades (EFAM, EMIL, EMPRODEM) y sus actividades dentro del ecosistema. Esta validación asegura que todas las operaciones cumplan con los estándares de calidad y sostenibilidad de COCOGUM.",
            "principles": [
                {"title": "Validación de entidades", "desc": "Todas las empresas familiares (EFAM), comunitarias (EMIL) y promotoras (EMPRODEM) pasan por procesos de certificación."},
                {"title": "Verificación de actividades", "desc": "Cada actividad productiva, comercial o social es verificada para asegurar que cumple con los principios naturales."},
                {"title": "Estándares de sostenibilidad", "desc": "Todas las actividades deben demostrar que contribuyen positivamente al ecosistema natural y social."},
                {"title": "Mejora continua", "desc": "El sistema de validación se actualiza constantemente basado en resultados y retroalimentación."}
            ]
        }
    },
    "recursos": {
        "title": "Vigilancia para el aprovechamiento racional de los recursos",
        "subtitle": "Monitoreo inteligente del uso de recursos naturales",
        "content": {
            "intro": "Implementamos sistemas avanzados de monitoreo y vigilancia para asegurar que el aprovechamiento de los recursos naturales sea racional, sostenible y beneficioso para toda la comunidad. Esta vigilancia activa previene la sobreexplotación y promueve la regeneración.",
            "principles": [
                {"title": "Monitoreo en tiempo real", "desc": "Seguimiento continuo del uso de recursos naturales: agua, suelo, bosques, minerales."},
                {"title": "Límites sostenibles", "desc": "Establecimiento de límites de extracción basados en la capacidad regenerativa de cada ecosistema."},
                {"title": "Alertas tempranas", "desc": "Sistema de alertas que previene antes de que se alcancen niveles críticos de explotación."},
                {"title": "Restauración activa", "desc": "Programas obligatorios de restauración y mejoramiento de los recursos utilizados."}
            ]
        }
    },
    "tecnologia": {
        "title": "Apoyo y tecnología para el aprovechamiento integral de los ecosistemas",
        "subtitle": "Tecnología al servicio de la integración ecosistémica",
        "content": {
            "intro": "Desarrollamos y proporcionamos tecnologías apropiadas que permiten el aprovechamiento integral y sostenible de los ecosistemas. Estas tecnologías están diseñadas para potenciar las capacidades naturales sin degradar el ambiente.",
            "principles": [
                {"title": "Tecnologías apropiadas", "desc": "Selección de tecnologías que se adaptan a las condiciones locales y respetan los ciclos naturales."},
                {"title": "Integración sistémica", "desc": "Las tecnologías se integran de manera que potencien todo el ecosistema, no solo partes aisladas."},
                {"title": "Transferencia de conocimiento", "desc": "Capacitación continua para que las comunidades dominen y adapten las tecnologías."},
                {"title": "Innovación colaborativa", "desc": "Desarrollo conjunto de soluciones tecnológicas basadas en las necesidades reales de las comunidades."}
            ]
        }
    },
    "equidad": {
        "title": "Aprovechamiento equitativo de lo social y lo técnico",
        "subtitle": "Distribución justa de oportunidades y conocimientos",
        "content": {
            "intro": "Garantizamos que todos los participantes del ecosistema tengan acceso equitativo tanto a las oportunidades sociales como a los conocimientos técnicos. La equidad no significa uniformidad, sino oportunidades justas según las capacidades y contribuciones de cada quien.",
            "principles": [
                {"title": "Acceso universal al conocimiento", "desc": "Toda persona tiene derecho a acceder a la formación técnica necesaria para participar plenamente."},
                {"title": "Oportunidades sociales", "desc": "Participación activa en la toma de decisiones y en los beneficios generados por la comunidad."},
                {"title": "Distribución proporcional", "desc": "Los beneficios se distribuyen en proporción a la contribución real de cada participante."},
                {"title": "Movilidad social", "desc": "Posibilidad real de mejorar la posición social a través del esfuerzo y la contribución al ecosistema."}
            ]
        }
    },
    "gobernanza": {
        "title": "Optimización y gobernanza distributiva",
        "subtitle": "Decisiones colectivas para el beneficio de todos",
        "content": {
            "intro": "Implementamos sistemas de gobernanza que distribuyen el poder de decisión entre todos los participantes del ecosistema, asegurando que las decisiones beneficien al conjunto y no solo a grupos particulares. Esta gobernanza está diseñada para ser eficiente y representativa.",
            "principles": [
                {"title": "Participación representativa", "desc": "Todos los niveles del ecosistema (EFAM, EMIL, EMPRODEM) tienen voz en las decisiones que los afectan."},
                {"title": "Transparencia en decisiones", "desc": "Todos los procesos de toma de decisiones son públicos y auditables."},
                {"title": "Consenso inteligente", "desc": "Búsqueda de soluciones que beneficien al mayor número de participantes."},
                {"title": "Responsabilidad distribuida", "desc": "Las responsabilidades se distribuyen según las capacidades y el nivel de participación."}
            ]
        }
    },
    "escalabilidad": {
        "title": "Escalabilidad multi región-país",
        "subtitle": "Crecimiento sostenible sin perder la identidad local",
        "content": {
            "intro": "Diseñamos el ecosistema COCOGUM para crecer de manera orgánica y sostenible, manteniendo su efectividad desde el nivel local hasta el internacional. Esta escalabilidad respeta las particularidades culturales y ambientales de cada región.",
            "principles": [
                {"title": "Crecimiento orgánico", "desc": "Expansión gradual que respeta los ritmos naturales y las capacidades locales."},
                {"title": "Adaptación cultural", "desc": "El sistema se adapta a las particularidades culturales, legales y ambientales de cada región."},
                {"title": "Interconexión inteligente", "desc": "Las diferentes regiones se conectan manteniendo su autonomía y características propias."},
                {"title": "Estándares globales", "desc": "Principios universales que aseguran la coherencia del ecosistema a nivel mundial."}
            ]
        }
    }
}

# Lista de noticias y comunicados
NEWS_COMMUNICATIONS_DATA = {
    "novedades": {
        "title": "Novedades para todos",
        "subtitle": "Últimas actualizaciones y mejoras del ecosistema COCOGUM",
        "content": {
            "intro": "Mantenemos informada a toda la comunidad sobre las novedades, actualizaciones, mejoras y nuevas funcionalidades que se implementan en el ecosistema COCOGUM. Estas novedades están diseñadas para mejorar la experiencia de todos los participantes.",
            "principles": [
                {"title": "Actualizaciones regulares", "desc": "Informamos periódicamente sobre las mejoras y nuevas funcionalidades de la plataforma."},
                {"title": "Transparencia total", "desc": "Todas las modificaciones y mejoras son comunicadas de manera clara y accesible."},
                {"title": "Participación comunitaria", "desc": "Las novedades incluyen sugerencias y necesidades expresadas por la comunidad."},
                {"title": "Acceso universal", "desc": "Toda la información está disponible para todos los participantes del ecosistema."}
            ]
        }
    },
    "noticias": {
        "title": "Noticias de Importancia",
        "subtitle": "Información relevante que afecta al ecosistema COCOGUM",
        "content": {
            "intro": "Compartimos noticias importantes que impactan directa o indirectamente el funcionamiento del ecosistema COCOGUM. Estas noticias incluyen cambios regulatorios, oportunidades de crecimiento, alianzas estratégicas y acontecimientos relevantes.",
            "principles": [
                {"title": "Relevancia directa", "desc": "Solo compartimos noticias que tienen impacto real en el ecosistema y sus participantes."},
                {"title": "Análisis contextual", "desc": "Cada noticia incluye análisis sobre cómo afecta específicamente a COCOGUM."},
                {"title": "Comunicación oportuna", "desc": "Las noticias importantes se comunican tan pronto como sea posible."},
                {"title": "Fuentes confiables", "desc": "Toda la información proviene de fuentes verificadas y confiables."}
            ]
        }
    },
    "solicitudes": {
        "title": "Solicitudes",
        "subtitle": "Canal oficial para peticiones y requerimientos de la comunidad",
        "content": {
            "intro": "Proporcionamos un canal formal y organizado para que todos los participantes del ecosistema puedan hacer solicitudes, peticiones, sugerencias y requerimientos. Este sistema asegura que todas las voces sean escuchadas y atendidas de manera adecuada.",
            "principles": [
                {"title": "Proceso estructurado", "desc": "Cada solicitud sigue un proceso claro desde su recepción hasta su resolución."},
                {"title": "Seguimiento transparente", "desc": "Todos pueden hacer seguimiento al estado de sus solicitudes y las respuestas recibidas."},
                {"title": "Priorización justa", "desc": "Las solicitudes se priorizan según su impacto en el bienestar del ecosistema."},
                {"title": "Retroalimentación garantizada", "desc": "Todas las solicitudes reciben respuesta, aunque no todas puedan ser implementadas."}
            ]
        }
    }
}

# Lista de respaldos del ecosistema
SUPPORT_SYSTEMS_DATA = {
    "vavir": {
        "title": "VAVIR",
        "subtitle": "Sistema de Valores Virtuales y verificación de respaldos",
        "content": {
            "intro": "VAVIR es el sistema central de gestión de Valores Virtuales que garantiza la autenticidad, respaldo y circulación de la moneda del ecosistema COCOGUM. Este sistema asegura que cada valor virtual esté respaldado por contribuciones reales y verificables.",
            "principles": [
                {"title": "Emisión controlada", "desc": "Los valores virtuales solo se emiten cuando hay respaldo real documentado y verificado."},
                {"title": "Trazabilidad completa", "desc": "Cada valor virtual puede ser rastreado desde su creación hasta su uso final."},
                {"title": "Verificación automática", "desc": "Sistema automatizado de verificación que valida continuamente los respaldos."},
                {"title": "Transparencia total", "desc": "Todas las transacciones y respaldos son públicos y auditables."}
            ]
        }
    },
    "red-comercial": {
        "title": "Red Comercial",
        "subtitle": "Sistema circulatorio de recursos y oportunidades",
        "content": {
            "intro": "La Red Comercial funciona como el sistema sanguíneo del ecosistema COCOGUM, facilitando la circulación de recursos, productos, servicios y oportunidades entre todos los participantes. Esta red conecta productores directamente con consumidores.",
            "principles": [
                {"title": "Comercio directo", "desc": "Conexión directa entre productores y consumidores eliminando intermediarios innecesarios."},
                {"title": "Precios justos", "desc": "Sistema de precios que beneficia tanto a productores como a consumidores."},
                {"title": "Logística integrada", "desc": "Sistema de distribución que optimiza recursos y reduce costos."},
                {"title": "Calidad garantizada", "desc": "Productos y servicios certificados según estándares del ecosistema."}
            ]
        }
    },
    "red-tecnica": {
        "title": "Red Técnica",
        "subtitle": "Sistema nervioso de conocimiento y desarrollo técnico",
        "content": {
            "intro": "La Red Técnica funciona como el sistema nervioso del ecosistema, coordinando el conocimiento técnico, la innovación y el desarrollo de capacidades. Esta red asegura que la inteligencia colectiva beneficie a todos los participantes.",
            "principles": [
                {"title": "Conocimiento compartido", "desc": "Toda la información técnica se comparte libremente entre los participantes."},
                {"title": "Innovación colaborativa", "desc": "Desarrollo conjunto de soluciones técnicas basadas en necesidades reales."},
                {"title": "Capacitación continua", "desc": "Programas permanentes de formación técnica para todos los niveles."},
                {"title": "Desarrollo sostenible", "desc": "Todas las soluciones técnicas respetan los principios de sostenibilidad."}
            ]
        }
    },
    "red-comunal": {
        "title": "Red Comunal",
        "subtitle": "Sistema linfático de protección y fortaleza comunitaria",
        "content": {
            "intro": "La Red Comunal funciona como el sistema linfático del ecosistema, proporcionando protección, defensa y fortaleza a todas las comunidades participantes. Esta red asegura que ninguna comunidad quede desprotegida o aislada.",
            "principles": [
                {"title": "Protección mutua", "desc": "Las comunidades se protegen mutuamente ante dificultades y amenazas externas."},
                {"title": "Fortaleza colectiva", "desc": "La unión de comunidades genera una fuerza mayor que la suma de las partes."},
                {"title": "Comunicación efectiva", "desc": "Sistema de comunicación que mantiene informadas y conectadas a todas las comunidades."},
                {"title": "Respuesta rápida", "desc": "Capacidad de responder rápidamente ante emergencias o necesidades urgentes."}
            ]
        }
    }
}

class HomeView(TemplateView):
    template_name = "home.html"

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx.update({
            "project_name": getattr(settings, "PROJECT_NAME", "COCOGUM Central"),
            "generated_at": timezone.now(),
            "repo_url": getattr(settings, "REPO_URL", None),
            "objectives": [
                {"title": "No inventamos, obedecemos las normas naturales", "slug": "normas-naturales", "description": "Alineamos la producción, el consumo y la organización comunitaria con ciclos regenerativos, energía disponible y cooperación natural.", "link_text": "Ver normas naturales"},
                {"title": "La comunidad integrada a los ecosistemas", "slug": "comunidad-ecosistemas", "description": "Reconocemos a la comunidad como parte activa del ecosistema: cuida, aprovecha, regenera y responde por el territorio que la sostiene.", "link_text": "Ver integración"},
                {"title": "Todos repartidos por área de actividad humana", "slug": "areas-actividad", "description": "Ordenamos el territorio y el trabajo por funciones compatibles para producir mejor, reducir conflictos y proteger los recursos comunes.", "link_text": "Ver áreas"},
                {"title": "La Integración en Unidades Múltiples", "slug": "integracion-solucion", "description": "Unimos familias, comunidades, recursos y conocimiento técnico en unidades que colaboran sin perder autonomía operativa.", "link_text": "Ver integración"},
                {"title": "Vamos a producir por resultados", "slug": "produccion-resultados", "description": "Medimos cada actividad por bienestar real, productividad verificable, valor agregado local y mejoras concretas para la comunidad.", "link_text": "Ver resultados"},
                {"title": "Redes que unen transversalmente", "slug": "unidades-multiples", "description": "Conectamos unidades especializadas mediante redes comerciales, técnicas y comunales para que el sistema no dependa de un solo punto.", "link_text": "Ver redes"},
                {"title": "Usaremos Valores Virtuales entre nosotros", "slug": "valores-virtuales", "description": "VAVIR representa valor real respaldado por trabajo, recursos y verificaciones internas, permitiendo intercambios auditables entre participantes.", "link_text": "Ver VAVIR"},
                {"title": "La Organización Jerárquica Empresarial que es de todos", "slug": "organizacion-jerarquica", "description": "Definimos roles, responsabilidades y niveles de coordinación para que la autoridad sirva a la eficiencia común, no a la exclusión.", "link_text": "Ver organización"},
                {"title": "Equidad para todo, Social, Técnica y Económica", "slug": "equidad-integral", "description": "Buscamos acceso justo al conocimiento, la participación y los beneficios, reconociendo la contribución real de cada integrante.", "link_text": "Ver equidad"},
                {"title": "Estructura de apoyo", "slug": "estructura-apoyo", "description": "Sostenemos el ecosistema con soporte técnico, formación, asesoría, comunicación y sistemas de verificación para operar con continuidad.", "link_text": "Ver apoyos"},
            ],
            "future_portals": [
                {"name": "Portal Colombia", "status": "Plan", "url": "https://cocogum.com.co", "flag": "🇨🇴", "country_code": "CO"},
                {"name": "Portal Brasil", "status": "Exploración", "url": "/en-construccion/", "flag": "🇧🇷", "country_code": "BR"},
                {"name": "Portal Ecuador", "status": "Exploración", "url": "/en-construccion/", "flag": "🇪🇨", "country_code": "EC"},
                {"name": "Portal Venezuela", "status": "Exploración", "url": "/en-construccion/", "flag": "🇻🇪", "country_code": "VE"},
                {"name": "Portal México", "status": "Exploración", "url": "/en-construccion/", "flag": "🇲🇽", "country_code": "MX"},
                {"name": "Portal Perú", "status": "Exploración", "url": "/en-construccion/", "flag": "🇵🇪", "country_code": "PE"},
            ],
            "platform_features": [
                {"title": "Identidad", "slug": "identidad", "description": "Identidad única y verificable para cada participante"},
                {"title": "Certificación", "slug": "certificacion", "description": "Verificación y certificación para los Valores Virtuales"},
                {"title": "Validación", "slug": "validacion", "description": "Certificación y verificación de entidades y sus actividades"},
                {"title": "Recursos", "slug": "recursos", "description": "Vigilancia para el aprovechamiento racional de los recursos"},
                {"title": "Tecnología", "slug": "tecnologia", "description": "Apoyo y tecnología para el aprovechamiento integral de los ecosistemas"},
                {"title": "Equidad", "slug": "equidad", "description": "Aprovechamiento equitativo de lo social y lo técnico"},
                {"title": "Gobernanza", "slug": "gobernanza", "description": "Optimización y gobernanza distributiva"},
                {"title": "Escalabilidad", "slug": "escalabilidad", "description": "Escalabilidad multi región-país"},
            ],
            "news_communications": [
                {"title": "Novedades para todos", "slug": "novedades", "description": "Últimas actualizaciones y mejoras del ecosistema"},
                {"title": "Noticias de Importancia", "slug": "noticias", "description": "Información relevante que afecta al ecosistema"},
                {"title": "Solicitudes", "slug": "solicitudes", "description": "Canal oficial para peticiones de la comunidad"},
            ],
            "support_systems": [
                {"title": "VAVIR", "slug": "vavir", "description": "Sistema de Valores Virtuales y verificación de respaldos"},
                {"title": "Red Comercial", "slug": "red-comercial", "description": "Sistema circulatorio de recursos y oportunidades"},
                {"title": "Red Técnica", "slug": "red-tecnica", "description": "Sistema nervioso de conocimiento y desarrollo técnico"},
                {"title": "Red Comunal", "slug": "red-comunal", "description": "Sistema linfático de protección y fortaleza comunitaria"},
            ],
        })
        return ctx

class ObjectiveDetailView(TemplateView):
    template_name = "objective_detail.html"

    objective_images = {
        "normas-naturales": "images/fotos/familiacocogum.webp",
        "comunidad-ecosistemas": "images/fotos/familiacocogum.webp",
        "areas-actividad": "images/logos/integracocogum350.fw.webp",
        "integracion-solucion": "images/logos/integracol350.fw.webp",
        "produccion-resultados": "images/logos/logococogum.webp",
        "unidades-multiples": "images/logos/redtecnica400.webp",
        "valores-virtuales": "images/logos/logococogum.webp",
        "organizacion-jerarquica": "images/logos/integracioncolombia350.fw.webp",
        "equidad-integral": "images/logos/redcomunal400.webp",
        "estructura-apoyo": "images/logos/redcomercial400.webp",
    }

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        slug = kwargs.get('slug')
        objective = OBJECTIVES_DATA.get(slug)

        if not objective:
            from django.http import Http404
            raise Http404("Objetivo no encontrado")

        ctx.update({
            "project_name": getattr(settings, "PROJECT_NAME", "COCOGUM Central"),
            "objective": objective,
            "slug": slug,
            "image_path": self.objective_images.get(slug, "images/fotos/familiacocogum.webp"),
            "short_points": objective.get("content", {}).get("principles", [])[:3],
        })
        return ctx


class UnderConstructionView(TemplateView):
    template_name = "en_construccion.html"

class NormasNaturalesView(TemplateView):
    template_name = "normas_naturales.html"
    
    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx.update({
            "project_name": getattr(settings, "PROJECT_NAME", "COCOGUM Central"),
        })
        return ctx

class PlatformFeatureDetailView(TemplateView):
    template_name = "platform_feature_detail.html"
    
    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        slug = kwargs.get('slug')
        feature_data = PLATFORM_FEATURES_DATA.get(slug)
        
        if not feature_data:
            from django.http import Http404
            raise Http404("Característica no encontrada")
            
        ctx.update({
            "project_name": getattr(settings, "PROJECT_NAME", "COCOGUM Central"),
            "feature": feature_data,
            "slug": slug,
        })
        return ctx

class NewsCommunicationDetailView(TemplateView):
    template_name = "news_communication_detail.html"
    
    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        slug = kwargs.get('slug')
        news_data = NEWS_COMMUNICATIONS_DATA.get(slug)
        
        if not news_data:
            from django.http import Http404
            raise Http404("Sección no encontrada")
            
        ctx.update({
            "project_name": getattr(settings, "PROJECT_NAME", "COCOGUM Central"),
            "news_item": news_data,
            "slug": slug,
        })
        return ctx

class SupportSystemDetailView(TemplateView):
    template_name = "support_system_detail.html"
    
    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        slug = kwargs.get('slug')
        support_data = SUPPORT_SYSTEMS_DATA.get(slug)
        
        if not support_data:
            from django.http import Http404
            raise Http404("Sistema de respaldo no encontrado")
            
        ctx.update({
            "project_name": getattr(settings, "PROJECT_NAME", "COCOGUM Central"),
            "support_system": support_data,
            "slug": slug,
        })
        return ctx

def health(request):
    return HttpResponse("ok")
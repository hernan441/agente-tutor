"""Banco de frases para la simulación del ciclo lectivo (alumnos ficticios, sin IA).

Cada entrega se arma combinando frases correctas, ideas erróneas y frases vagas según el nivel
del alumno; así 15 alumnos no escriben lo mismo y el agente tiene de todo para evaluar.
"""

ALIMENTOS = ["la leche chocolatada", "el aceite de girasol", "los fideos secos", "la polenta",
             "las galletitas de agua", "el yogur bebible", "los copos de maíz", "la mayonesa",
             "las milanesas de soja", "el pan lactal", "la gaseosa cola", "el dulce de leche",
             "las papas fritas de paquete", "la salsa de tomate", "el alfajor"]
PLANTAS = ["el tomate", "el maíz", "la papa", "el trigo", "la frutilla", "la banana", "la zanahoria",
           "la soja", "la manzana", "el girasol", "la lechuga", "el arroz", "la naranja", "la cebolla", "el durazno"]
FERMENTADOS = ["el pan", "el yogur", "la cerveza artesanal de mi tío", "el queso", "el chucrut",
               "la masa de pizza", "el kéfir", "el vinagre", "el salame", "las facturas"]
EMPRESAS = ["Bioceres", "La Serenísima", "Biogénesis Bagó", "una cervecería de la ciudad", "Rizobacter",
            "un laboratorio de vacunas", "Arcor", "una empresa de semillas", "Danone", "Chemtest"]
ZONAS = ["la falta de agua en el campo", "las plagas en las huertas de la ciudad", "el suero que tiran las queserías",
         "la contaminación del río", "la mastitis en los tambos", "el bagazo que sobra de las cervecerías",
         "los suelos pobres de la zona", "la sequía en los cultivos de maíz"]

BANCO = {
    ("BIO6-ALIM", "A1"): {
        "intro": "Elegí {alimento}.",
        "bien": ["En la etiqueta dice RNPA y RNE, así que alguien lo registró.",
                 "Sé que lo elabora una empresa de Córdoba porque figura en el paquete.",
                 "Tiene maíz entre los ingredientes y el maíz en Argentina casi todo es transgénico.",
                 "Sé que el aceite viene de semillas y que se refina.",
                 "Supongo que hay un organismo del Estado que controla, pero no sé cuál.",
                 "No sé si es transgénico: la etiqueta no lo dice y no sé si tiene que decirlo."],
        "mal": ["Transgénico quiere decir que tiene químicos.",
                "Creo que nadie controla lo que comemos, cada empresa hace lo que quiere.",
                "Si fuera orgánico no tendría genes.",
                "Los transgénicos se hacen en el laboratorio de la fábrica."],
        "vago": ["No sé mucho del tema.", "Es un alimento común que comemos siempre.", "Me parece que es sano."],
        "ia": "Respuesta de la IA: \"{alimento_cap} puede contener ingredientes derivados de cultivos genéticamente modificados, como el maíz o la soja. La seguridad de estos ingredientes es evaluada por agencias como la FDA y la EFSA, que determinan que son seguros para el consumo.\"",
        "pulido": "",
    },
    ("BIO6-ALIM", "A4"): {
        "intro": "Releí la respuesta que me dio la IA sobre {alimento}.",
        "bien": ["Estaba bien que el maíz y la soja pueden ser transgénicos.",
                 "Estaba mal que nombra a la FDA y la EFSA: en Argentina aprueban CONABIA, SENASA y la Dirección de Mercados.",
                 "Omitió que cada evento se aprueba caso por caso, no 'los transgénicos' en general.",
                 "Omitió que en el aceite refinado casi no queda ADN ni proteína del evento.",
                 "En la clase 3 vimos que la aprobación la firma la Secretaría de Agricultura y lleva años.",
                 "El control del producto en góndola es por el RNE y el RNPA, de ANMAT o la provincia.",
                 "La IA afirma que es seguro pero no dice de dónde lo saca: eso no es evidencia."],
        "mal": ["La IA tenía todo bien porque lo explica muy claro.",
                "Si no dice transgénico en la etiqueta entonces no tiene.",
                "Lo busqué en Google y dice lo mismo, así que está bien.",
                "El problema de los transgénicos es el glifosato que tienen adentro."],
        "vago": ["La IA dijo cosas bien y otras mal.", "Hay que tener cuidado con lo que dice la IA.",
                 "Corregí algunas partes."],
        "pulido": ("Tras analizar críticamente la respuesta generada, se identifican aciertos y omisiones relevantes. "
                   "Si bien es correcto que el maíz y la soja pueden derivar de cultivos genéticamente modificados, la "
                   "respuesta omite el marco regulatorio argentino, en el cual la aprobación de cada evento transgénico "
                   "requiere la intervención de la CONABIA, el SENASA y la Dirección de Mercados Agroalimentarios. "
                   "Asimismo, resulta fundamental destacar que los productos refinados presentan cantidades ínfimas de "
                   "ADN o proteínas del evento, lo cual reduce significativamente cualquier preocupación asociada."),
    },
    ("BIO6-MEJ", "A1"): {
        "intro": "Elegí {planta}.",
        "bien": ["Creo que hace 100 años era más chica y menos dulce.",
                 "Los agricultores guardaban las semillas de las mejores plantas, eso ya es mejorar.",
                 "Supongo que la cruzaron con otras variedades para que aguante más.",
                 "Sé que hay variedades distintas de la misma planta en la verdulería.",
                 "No sé si la que comemos es transgénica o no."],
        "mal": ["Antes las plantas eran naturales y ahora son artificiales.",
                "Para mejorar una planta siempre hay que hacerla transgénica.",
                "Los híbridos son transgénicos.",
                "Las semillas de la verdulería no tienen genes modificados porque son de campo."],
        "vago": ["Seguro cambió bastante.", "La gente la fue cambiando.", "No sé bien cómo era antes."],
        "pulido": "",
    },
    ("BIO6-MEJ", "A2"): {
        "intro": "Mi línea de tiempo, de la técnica más vieja a la más nueva:",
        "bien": ["1) Selección: hace 10.000 años se guardaban las semillas de las mejores plantas, como el maíz que viene del teosinte.",
                 "2) Cruzamiento: se cruzan dos variedades para juntar características, como los maíces híbridos.",
                 "3) Mutagénesis: con radiación o químicos se generan mutaciones al azar, hay trigos y arroces así.",
                 "4) Transgénesis: se inserta un gen de otra especie y eso es un evento, como la soja RR o el trigo HB4 que tiene un gen de girasol.",
                 "5) Edición génica con CRISPR: se corta el ADN en un lugar preciso y se cambia un gen propio.",
                 "Un transgénico tiene ADN de otra especie; una planta editada puede no tener ADN foráneo al final.",
                 "En Argentina la Resolución 173/2015 (hoy 21/2021) dice que un editado se consulta caso por caso y si no tiene una combinación nueva de material genético no es OGM.",
                 "Según el Cuaderno 5, la edición tarda pocos años y la selección décadas."],
        "mal": ["Editar es lo mismo que hacer un transgénico.",
                "CRISPR siempre pone genes de otra especie.",
                "La mutagénesis es la técnica más nueva de todas.",
                "Primero apareció la transgénesis y después el cruzamiento.",
                "Los híbridos del súper son transgénicos."],
        "vago": ["Hay muchas técnicas para mejorar plantas.", "La ciencia avanzó mucho.",
                 "Cada técnica tiene ventajas y desventajas."],
        "pulido": ("La evolución del mejoramiento vegetal puede sintetizarse en cinco etapas fundamentales: la selección "
                   "masal practicada desde el Neolítico, la hibridación sistemática basada en los principios mendelianos, "
                   "la mutagénesis inducida mediante agentes físicos y químicos, la transgénesis, que permite incorporar "
                   "secuencias de especies no relacionadas, y la edición génica mediante sistemas CRISPR/Cas9. Cabe "
                   "destacar que, en el marco normativo argentino, los productos editados se evalúan caso por caso, "
                   "considerándose no OGM cuando no presentan una nueva combinación de material genético."),
    },
    ("BIO6-FERM", "A1"): {
        "intro": "Pienso en {fermentado}.",
        "bien": ["Sé que la levadura es algo vivo porque si el agua está muy caliente no funciona.",
                 "Creo que la levadura come el azúcar y larga gas, por eso la masa crece.",
                 "Supongo que en el yogur hay bacterias que lo ponen ácido.",
                 "No sé qué gas es el que hace los agujeritos del pan."],
        "mal": ["La levadura es un polvo químico que hace que crezca.",
                "La masa crece por el aire que le metemos al amasar.",
                "Las bacterias siempre son malas, por eso hay que hervir todo.",
                "El yogur se hace solo dejando la leche en la heladera."],
        "vago": ["Es algo que se usa en la cocina.", "Mi abuela lo hace siempre.", "No sé bien cómo funciona."],
        "pulido": "",
    },
    ("BIO6-FERM", "A2"): {
        "intro": "Hice el experimento del globo.",
        "bien": ["Hipótesis: si pongo más azúcar, el globo se infla más rápido.",
                 "Cambié solo la cantidad de azúcar (una cucharada y tres cucharadas).",
                 "Mantuve igual el agua tibia (200 ml a unos 35 °C), la levadura (una cucharadita) y las botellas iguales.",
                 "Armé una botella control sin azúcar y el globo casi no se infló.",
                 "A los 30 minutos medí el perímetro del globo con un hilo: 18 cm con una cucharada y 26 cm con tres.",
                 "El gas es dióxido de carbono (CO2): la levadura es un hongo que sin oxígeno transforma la glucosa en alcohol y CO2.",
                 "Conclusión: con más azúcar se infló más, como decía la hipótesis, pero lo hice una sola vez y habría que repetirlo.",
                 "En la clase 2 vimos que a más de 50-60 °C la levadura muere, por eso usé agua tibia."],
        "mal": ["El gas que infla el globo es oxígeno.",
                "La levadura se derrite con el agua caliente.",
                "No hice control porque ya sabía lo que iba a pasar.",
                "Cambié el azúcar y también la temperatura del agua para que fuera más rápido.",
                "La conclusión es que la levadura funciona, como dice internet."],
        "vago": ["El globo se infló.", "Salió bien el experimento.", "Fue divertido hacerlo."],
        "pulido": ("El presente experimento tuvo como objetivo evaluar el efecto de la concentración de sacarosa sobre la "
                   "actividad fermentativa de Saccharomyces cerevisiae. Se plantearon dos tratamientos y un control negativo, "
                   "manteniéndose constantes el volumen de agua, la temperatura y la masa de levadura. Los resultados "
                   "evidenciaron una mayor producción de dióxido de carbono en el tratamiento con mayor concentración de "
                   "sustrato, lo cual es consistente con la cinética de la fermentación alcohólica anaeróbica."),
    },
    ("BIO6-EMP", "A1"): {
        "intro": "La empresa que elegí es {empresa}.",
        "bien": ["Creo que usa bacterias o levaduras para hacer sus productos.",
                 "Sé que hace semillas que aguantan la sequía, como el trigo HB4.",
                 "Supongo que empezó en una universidad o con científicos.",
                 "No sé quién le da permiso para vender lo que hace."],
        "mal": ["La biotecnología es solo hacer transgénicos.",
                "Todas las empresas de biotecnología son de afuera.",
                "Cuando inventás algo ya lo podés vender al otro día.",
                "Si tenés la patente ya podés venderlo."],
        "vago": ["Es una empresa grande.", "Hace productos que se venden mucho.", "Me la nombraron en casa."],
        "pulido": "",
    },
    ("BIO6-EMP", "A2"): {
        "intro": "Mi startup quiere resolver {zona}.",
        "bien": ["El producto es un biofertilizante con bacterias que fijan nitrógeno, para no usar tanto fertilizante químico.",
                 "La técnica es fermentación: crecer las bacterias en tanques y después envasarlas.",
                 "Como es un agroinsumo lo tiene que aprobar SENASA.",
                 "Si fuera una semilla transgénica pasaría por CONABIA, SENASA y la Dirección de Mercados.",
                 "Lo protegería con una patente en el INPI, que dura unos 20 años, pero la patente no me deja vender: eso lo autoriza el regulador.",
                 "Lo financiaría con un fondo de la Agencia I+D+i (FONTAR) y después buscando inversores.",
                 "Riesgo ético: que el producto sea caro y solo lo puedan comprar los productores grandes.",
                 "Según el Cuaderno 10, el camino de la idea a la góndola puede llevar más de 10 años."],
        "mal": ["Lo aprobaría ANMAT porque es para el campo.",
                "Con la patente ya lo puedo vender en todo el país.",
                "No hace falta aprobación porque es natural.",
                "Lo vendería apenas tenga el primer prototipo."],
        "vago": ["Sería una empresa muy innovadora.", "Ayudaría a mucha gente.", "Habría que conseguir plata."],
        "pulido": ("Nuestra startup, AgroBioSol, propone una solución disruptiva basada en consorcios microbianos "
                   "promotores del crecimiento vegetal, producidos mediante fermentación sumergida a escala piloto. "
                   "El producto requerirá la inscripción ante el SENASA como agroinsumo, mientras que la protección de "
                   "la propiedad intelectual se instrumentará mediante una solicitud de patente ante el INPI. El modelo "
                   "de financiamiento combina instrumentos públicos de la Agencia I+D+i con capital de riesgo."),
    },
}

AUTOEVAL = [
    ["", "no se", "Me fue bien."],                                                            # nivel 0
    ["Me fue más o menos.", "Creo que entendí algo.", "Más o menos, me cuesta."],             # nivel 1
    ["Entendí bien la parte de {tema}, me falta lo de las normas.",
     "Entendí {tema}, pero no me queda claro quién controla qué.",
     "Lo de {tema} lo entendí; me confunden los nombres de los organismos."],                 # nivel 2
    ["Entendí {tema}; me falta saber cómo se mide en la práctica, voy a releer el cuaderno.",
     "Entendí {tema}. Me falta relacionarlo con lo que vimos antes; mi próximo paso es armar un cuadro.",
     "Entendí {tema}; me falta la parte de tiempos y costos, voy a preguntar en clase."],     # nivel 3
]
TEMAS = {"BIO6-ALIM": "qué es un evento", "BIO6-MEJ": "el orden de las técnicas",
         "BIO6-FERM": "qué hace la levadura", "BIO6-EMP": "quién aprueba cada producto"}

PREGUNTAS = {
    "BIO6-ALIM": [["¿Para cuándo es?"], ["¿Los transgénicos hacen mal?"],
                  ["¿Por qué la etiqueta no dice si es transgénico?"],
                  ["Si el aceite refinado casi no tiene ADN del evento, ¿por qué igual se discute tanto?"]],
    "BIO6-MEJ": [["¿Entra en la prueba?"], ["¿CRISPR es peligroso?"],
                 ["¿Hay alguna planta editada que ya se venda en Argentina?"],
                 ["Si un editado no es OGM, ¿cómo se puede controlar que no tenga ADN foráneo?"]],
    "BIO6-FERM": [["¿Hay que entregar foto sí o sí?"], ["¿Todas las levaduras son iguales?"],
                  ["¿Por qué el pan no tiene alcohol si la levadura hace alcohol?"],
                  ["¿Se podría usar el CO2 de una cervecería para algo útil en vez de tirarlo?"]],
    "BIO6-EMP": [["¿Cuántas carillas son?"], ["¿Cuánto gana una empresa así?"],
                 ["¿Cuánto cuesta aprobar un producto en SENASA?"],
                 ["Si la patente hace público el invento, ¿no conviene más el secreto industrial?"]],
}

USO_IA = [
    ["", "No."],                                                                               # nivel 0
    ["Usé ChatGPT.", "Sí, un poco."],                                                          # nivel 1
    ["Usé Gemini para ordenar las ideas y corregí que hablaba de la FDA.",
     "Le pregunté a ChatGPT y le saqué una parte que no coincidía con la clase."],             # nivel 2
    ["Usé Claude para revisar la redacción; le corregí que mezclaba técnicas y le pedí que citara la fuente, "
     "y como no pudo, lo chequeé con el cuaderno.",
     "Le pregunté a ChatGPT y comparé con el cuaderno: la IA confundía editado con transgénico. La próxima vez "
     "le pido que me diga de dónde saca cada dato."],                                          # nivel 3
]

CAMBIOS = ["Corregí lo que me marcaste: saqué la idea que estaba mal y agregué lo de la clase con la fuente.",
           "Agregué lo que faltaba y expliqué mejor por qué, citando el cuaderno.",
           "Cambié la parte que estaba mal y agregué dos cosas que vimos en clase."]

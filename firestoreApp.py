import firebase_admin
import pandas as pd
import psycopg2
import streamlit as st
from firebase_admin import credentials, firestore

# Conexión a Firebase
#if not firebase_admin._apps:
#    cred = credentials.Certificate("keys.json")
#    firebase_admin.initialize_app(cred)
# Conexión a Firebase
if not firebase_admin._apps:

    if "firebase" in st.secrets:
        cred = credentials.Certificate(
            dict(st.secrets["firebase"])
        )

    else:
        cred = credentials.Certificate("keys.json")

    firebase_admin.initialize_app(cred)

db = firestore.client()

collection_ref = db.collection("movies")
# Función para recuperar todos los filmes de Firestore
def cargar_peliculas():
    docs = collection_ref.stream()
    peliculas = [doc.to_dict() for doc in docs]
    return pd.DataFrame(peliculas)
# Cargar el dataset al iniciar la aplicación
df = cargar_peliculas()
# Función para buscar filmes por título
def buscar_peliculas(titulo):
    resultado = df[df["Name"].str.contains(
        titulo, case=False, na=False, regex=False
    )]
    return resultado
# Función para filtrar filmes por director
def filtrar_director(director):
    resultado = df[df["Director"] == director]
    return resultado

# Función para conectar con PostgreSQL
def conectar_postgres():
    conn = psycopg2.connect(
        host=st.secrets["postgres"]["host"],
        port=st.secrets["postgres"]["port"],
        dbname=st.secrets["postgres"]["dbname"],
        user=st.secrets["postgres"]["user"],
        password=st.secrets["postgres"]["password"],
        sslmode=st.secrets["postgres"]["sslmode"]
    )
    return conn
# Función para insertar comentarios en PostgreSQL
def guardar_comentario(email, comment):
    conn = conectar_postgres()

    try:
        with conn.cursor() as cursor:
            cursor.execute(
                "INSERT INTO people (email, comment) VALUES (%s, %s)",
                (email, comment)
            )
        conn.commit()
    finally:
        conn.close()

# Función para recuperar comentarios de PostgreSQL
def cargar_comentarios():
    conn = conectar_postgres()

    try:
        with conn.cursor() as cursor:
            cursor.execute("SELECT email, comment FROM people")
            registros = cursor.fetchall()

        df_comentarios = pd.DataFrame(
            registros,
            columns=["email", "comment"]
        )

        return df_comentarios

    finally:
        conn.close()


st.title("Netflix APP")
     
# Checkbox para visualizar todos los filmes
mostrar_filmes = st.sidebar.checkbox("Mostrar todos los filmes")
if mostrar_filmes:
    st.header("Todos los filmes")
    st.dataframe(df)
# Buscar filmes por título
titulo_busqueda = st.sidebar.text_input("Título del filme:")
boton_buscar = st.sidebar.button("Buscar filmes")

if boton_buscar:
    if titulo_busqueda.strip():
        filmes_encontrados = buscar_peliculas(titulo_busqueda.strip())

        st.header("Resultados de la búsqueda")
        st.write("Total de filmes encontrados:", len(filmes_encontrados))
        st.dataframe(filmes_encontrados)

    else:
        st.warning("Por favor, escribe el título de una película")

#Filtrar filmes por director
lista_directores = sorted(df["Director"].dropna().unique())

director_seleccionado = st.sidebar.selectbox(
    "Seleccionar director:",
    lista_directores
)

boton_director = st.sidebar.button("Filtrar director")

if boton_director:
    filmes_director = filtrar_director(director_seleccionado)

    st.header(f"Filmes de {director_seleccionado}")

    st.write("Total de filmes encontrados:", len(filmes_director))

    st.dataframe(filmes_director)

# Formulario para insertar un nuevo filme
st.sidebar.header("Nuevo filme")

# Mostrar confirmación después de actualizar
if st.session_state.get("filme_guardado", False):
    st.sidebar.success("Filme guardado correctamente")
    st.session_state["filme_guardado"] = False
    
with st.sidebar.form("formulario_filme",clear_on_submit=True):
    Name = st.text_input("Nombre de la pelicula:")
    Genre = st.text_input("Género:")
    Director = st.text_input("Director:")
    Company = st.text_input("Compañía:")

    button = st.form_submit_button("Crear nuevo filme")

if button:
    if Name.strip() and Genre.strip() and Director.strip() and Company.strip():
         doc_ref = collection_ref.document()
         doc_ref.set({
            "Name": Name,
            "Genre": Genre,
            "Director":Director,
            "Company":Company
        })
         st.session_state["filme_guardado"] = True
         
         st.rerun()

    else:
        st.sidebar.warning("Por favor, completa todos los campos")

#Registrar comentarios de visitantes

st.sidebar.divider()
st.sidebar.header("Comentarios de visitantes")

with st.sidebar.form("formulario_comentarios"):

    email = st.text_input("Correo electrónico:")
    comment = st.text_area("Comentario:")

    boton_comentario = st.form_submit_button(
        "Guardar comentario"
    )

if boton_comentario:
    if email.strip() and comment.strip():

        try:
            guardar_comentario(
                email.strip(),
                comment.strip()
            )

            st.sidebar.success(
                "Comentario guardado correctamente"
            )

        except psycopg2.Error:
            st.sidebar.error(
                "No fue posible guardar el comentario"
            )

    else:
        st.sidebar.warning(
            "Por favor, completa todos los campos"
        )

#Visualizar comentarios de visitantes
boton_ver_comentarios = st.sidebar.button(
    "Mostrar comentarios"
)
if boton_ver_comentarios:
    try:
        df_comentarios = cargar_comentarios()

        st.header("Comentarios de visitantes")

        st.write(
            "Total de comentarios:",
            len(df_comentarios)
        )

        if df_comentarios.empty:
            st.info("Todavía no hay comentarios registrados")

        else:
            st.dataframe(df_comentarios)

    except psycopg2.Error:
        st.error("No fue posible recuperar los comentarios")
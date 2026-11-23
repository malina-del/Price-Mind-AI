
import streamlit as st
import pandas as pd
from difflib import SequenceMatcher


# 1. CONFIGURAREA PAGINII

from baza_de_date import (
    create_tables,
    insert_products,
    get_products,
    database_has_products,
    get_price_history
)




st.set_page_config(
    page_title="Smart Price Finder",
    page_icon="🔎",
    layout="wide"
)



# INITIALIZAREA BAZEI DE DATE

create_tables()

if not database_has_products():
    st.warning("⚠️ Baza de date este goală! Rulează mai întâi `python scraper.py` în terminal pentru a descărca produsele.")
    st.stop()

# Preluam produsele din baza de date
products = get_products()


# 3. ALGORITM DE RANKING

def calculate_score(product, max_price, match_score=100):

    # Scorul pretului: 40 puncte
    price_score = (1 - product["price"] / max_price) * 100

    price_score = max(0, min(100, price_score))

    # Scorul ratingului: 30 puncte
    rating_score = (product["rating"] / 5) * 100

    # Scorul specificatiilor: 30 puncte
    specs_score = match_score

    # Scorul final
    final_score = (
        price_score * 0.40
        + rating_score * 0.30
        + specs_score * 0.30
    )

    return round(final_score, 2)



# 4. FILTRAREA PRODUSELOR


def filter_products(
    data,
    category,
    budget,
    brand=None,
    min_memory=0,
    min_battery=0,
    require_5g=False
):

    results = []

    for product in data:

        if product["category"] != category:
            continue

        if product["price"] > budget:
            continue

        if brand and product["brand"] != brand:
            continue

        if product["memory"] < min_memory:
            continue

        if product["battery"] < min_battery:
            continue

        if require_5g and not product["5g"]:
            continue

        results.append(product)

    return results



# 5. CAUTAREA DUPA DENUMIRE

def search_by_name(data, name, budget):

    results = []

    for product in data:

        if smart_match(name, product) and product["price"] <= budget:
            results.append(product)

    return results



def smart_match(query, product, threshold=0.75):
    q_clean = query.lower().strip()
    # Căutăm simultan în nume, categorie și brand
    searchable_text = f"{product.get('name', '')} {product.get('category', '')} {product.get('brand', '')}".lower()
    
    # 1. Potrivire directă sau fără spații (ex: "smart watch" -> "smartwatch")
    if q_clean in searchable_text or q_clean.replace(" ", "") in searchable_text.replace(" ", ""):
        return True
    
    # 2. Toleranță la greșeli de tastare pe cuvinte (ex: "lapitop" -> "laptop")
    text_words = searchable_text.split()
    for q_word in q_clean.split():
        if not any(SequenceMatcher(None, q_word, t_word).ratio() >= threshold for t_word in text_words):
            return False
    return True

# 6. AFISAREA PRODUSELOR


def display_products(results):
    # 1. Afișăm graficul general al pieței
    display_market_chart(results)

    st.subheader("🏆 Cele mai bune rezultate")
    st.caption(f"Au fost găsite {len(results)} produse. Rezultatele sunt ordonate după scorul general.")

    # 2. Afișăm produsele în format grilă (câte 2 pe rând)
    for i in range(0, len(results), 2):
        col1, col2 = st.columns(2)

        for col, index in zip([col1, col2], [i, i + 1]):
            if index >= len(results):
                continue

            product = results[index]

            with col:
                with st.container(border=True):
                    st.markdown(f"### #{index + 1} {product['name']}")

                    try:
                        st.image(product["image"], use_container_width=True)
                    except Exception:
                        st.write("Imagine indisponibilă")

                    st.markdown(f"**Preț: {product['price']} lei**")
                    
                    stars = "⭐" * round(product["rating"])
                    st.write(f"{stars} {product['rating']}/5")
                    st.write(f"Magazin: {product['brand']}")
                    st.metric("Scor general", f"{product['score']}/100")

                    # --- NOU: Secțiunea de Istoric Preț ---
                    with st.expander("📉 Istoric Preț"):
                        history = get_price_history(product['id'])
                        
                        if len(history) > 1:
                            # Dacă avem mai mult de un preț, facem grafic liniar
                            df_hist = pd.DataFrame(history)
                            df_hist['recorded_at'] = pd.to_datetime(df_hist['recorded_at'])
                            df_hist = df_hist.set_index('recorded_at')
                            
                            st.line_chart(df_hist['price'])
                            
                            # Calculăm diferența față de primul preț înregistrat
                            price_drop = history[0]['price'] - history[-1]['price']
                            if price_drop > 0:
                                st.success(f"Ieftinit cu {price_drop:.2f} lei de la prima înregistrare!")
                            elif price_drop < 0:
                                st.error(f"S-a scumpit cu {abs(price_drop):.2f} lei.")
                        else:
                            st.info("Avem un singur preț înregistrat până acum. Rulează scraper-ul în altă zi pentru a vedea evoluția.")
                    # --------------------------------------

                    st.link_button("Vezi produsul", product["url"], use_container_width=True)

                    st.divider()
    st.link_button("Vezi produsul", product["url"], use_container_width=True)

  
                   

# 5.5 VIZUALIZARE DATE (GRAFICE)

def display_market_chart(results):
    if not results or len(results) < 2:
        return
        
    st.subheader("📊 Analiza Pieței: Preț vs. Rating")
    st.caption("Află care produse oferă cel mai bun raport calitate-preț (colțul stânga-sus este ideal).")
    
    # Transformăm lista de dicționare într-un tabel Pandas
    df = pd.DataFrame(results)
    
    # Streamlit are grafice native excelente
    st.scatter_chart(
        df,
        x="price",
        y="rating",
        color="brand",  # Fiecare brand va avea altă culoare
        
    )
    st.divider()


# 7. INTERFATA PRINCIPALA

st.title("🔎 Smart Price Finder")

st.markdown(
    "### Găsește produsul potrivit la cel mai bun preț."
)

st.write(
    "Compară produse, prețuri și ratinguri "
    "în funcție de preferințele tale."
)

st.divider()

# Bugetul este comun ambelor taburi
budget = st.number_input(
    "💰 Buget maxim (lei)",
    min_value=1,
    value=3000,
    step=100
)

# Cele doua taburi
tab1, tab2 = st.tabs([
    "🔍 Caut după denumire",
    "⚙️ Caut după parametri"
])



# TAB 1 - CAUTARE DUPA DENUMIRE


with tab1:

    st.subheader("Ce produs cauți?")

    with st.form("name_search_form"):

        product_name = st.text_input(
            "Denumirea produsului",
            placeholder="Ex: Samsung Galaxy S25"
        )

        search_name_button = st.form_submit_button(
            "Caută produse",
            use_container_width=True
        )

    if search_name_button:

        if not product_name.strip():

            st.warning("Introdu denumirea unui produs.")

        else:

            results = search_by_name(
                products,
                product_name,
                budget
            )

            if not results:

                st.error(
                    "Nu am găsit produse care să corespundă căutării și bugetului."
                )

            else:

                # Calcularea scorului
                for product in results:

                    product["score"] = calculate_score(
                        product,
                        budget
                    )

                # Ordonarea descrescatoare
                results = sorted(
                    results,
                    key=lambda x: x["score"],
                    reverse=True
                )

                # Primele 6 produse
                results = results[:6]

                display_products(results)


# TAB 2 - CAUTARE DUPA PARAMETRI

with tab2:

    st.subheader("Ce caracteristici dorești?")

    with st.form("spec_search_form"):

        category = st.selectbox(
            "Categoria produsului",
            [
                "Telefon",
                "Tabletă",
                "Smartwatch",
                "Laptop",
                "Căști"
            ]
        )

        available_brands = sorted({
            p["brand"]
            for p in products
            if p["category"] == category
        })

        brand = st.selectbox(
            "Brand preferat",
            ["Oricare"] + available_brands
        )

        min_memory = st.selectbox(
            "Memorie minimă (GB)",
            [0, 64, 128, 256, 512]
        )

        min_battery = st.number_input(
            "Capacitate minimă baterie (mAh)",
            min_value=0,
            value=0,
            step=500
        )

        require_5g = st.checkbox(
            "Doresc conectivitate 5G"
        )

        search_specs_button = st.form_submit_button(
            "Găsește cele mai bune produse",
            use_container_width=True
        )

    if search_specs_button:

        selected_brand = (
            None if brand == "Oricare" else brand
        )

        results = filter_products(
            products,
            category,
            budget,
            selected_brand,
            min_memory,
            min_battery,
            require_5g
        )

        if not results:

            st.warning(
                "Nu există produse care să respecte toate criteriile."
            )

        else:

            # Scorul specificatiilor
            for product in results:

                product["score"] = calculate_score(
                    product,
                    budget,
                    match_score=100
                )

            # Sortare dupa scor
            results = sorted(
                results,
                key=lambda x: x["score"],
                reverse=True
            )

            # Selectam maximum 6 produse
            results = results[:6]

            display_products(results)



# 8. FOOTER

st.divider()

st.caption(
    "Smart Price Finder | Python Project"
)

st.caption(
    "Versiune demonstrativă - datele produselor sunt fictive."
)



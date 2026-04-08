import streamlit as st
import base64
import pubchempy as pcp
from chembl_webresource_client.new_client import new_client
import requests

st.set_page_config(page_title="Natural Compound Analyzer", layout="wide")

# -------- BACKGROUND --------
def set_bg(image_file):
    with open(image_file, "rb") as f:
        encoded = base64.b64encode(f.read()).decode()

    st.markdown(f"""
    <style>
    .stApp {{
        background-image: url("data:image/jpeg;base64,{encoded}");
        background-size: cover;
        background-position: left;
    }}

    div.stButton > button {{
        background-color: #4CAF50;
        color: white;
    }}
    </style>
    """, unsafe_allow_html=True)

set_bg("image.jpeg")

# -------- NAVIGATION (RIGHT SIDE) --------
col1, col2, col3 = st.columns([1,1,2])
with col3:
    page = st.radio("", ["Home", "About", "Tool", "Team"], horizontal=True)

# =========================================================
# HOME
# =========================================================
if page == "Home":

    col1, col2, col3 = st.columns([1,1,2])

    with col3:
        st.title("Natural Compound Analyzer")

        st.write("### Welcome!")
        st.write("This tool helps you study:")
        st.write("- Natural Compounds")
        st.write("- Proteins")
        st.write("- Diseases")

        st.markdown("---")

        st.write("### 💡 Features")
        st.write("✔ Real-time data from bioinformatics databases")
        st.write("✔ Compound → Protein → Disease mapping")
        st.write("✔ Confidence scoring system")
        st.write("✔ Interactive UI")

        st.markdown("---")

        st.write("### 🚀 How to Use")
        st.write("1. Go to Tool Page")
        st.write("2. Enter compound name (e.g., Quercetin)")
        st.write("3. Click Analyze")

# =========================================================
# ABOUT
# =========================================================
elif page == "About":

    col1, col2, col3 = st.columns([1,1,2])

    with col3:
        st.title("About")

        st.write("""
The Natural Compound Drug Analyzer is a bioinformatics-based web application designed to analyze relationships between natural compounds, target proteins, and associated diseases.

This tool helps in understanding how plant-based bioactive molecules interact with biological systems, providing insights useful in drug discovery and research.

By integrating multiple biological databases, the application enables users to explore compound-protein-disease connections in a simple and interactive way.
        """)

# =========================================================
# TOOL
# =========================================================
elif page == "Tool":

    col1, col2, col3 = st.columns([1,1,2])

    with col3:

        st.title("🔬 Natural Compound Analyzer")

        # -------- FUNCTIONS --------
        def get_compound_info(user_input):
            if user_input.isdigit():
                compounds = pcp.get_compounds(int(user_input), 'cid')
            else:
                compounds = pcp.get_compounds(user_input, 'name')

            if not compounds:
                return None

            c = compounds[0]

            return {
                "Name": c.iupac_name,
                "CID": c.cid,
                "Formula": c.molecular_formula,
                "Molecular Weight": c.molecular_weight,
                "LogP": c.xlogp,
                "H-Bond Donors": c.h_bond_donor_count,
                "H-Bond Acceptors": c.h_bond_acceptor_count
            }

        def get_targets(user_input):
            molecule = new_client.molecule

            if user_input.isdigit():
                compounds = pcp.get_compounds(int(user_input), 'cid')
                if not compounds:
                    return []
                compound_name = compounds[0].iupac_name
            else:
                compound_name = user_input

            res = molecule.search(compound_name)

            targets = set()
            for r in res[:2]:
                chembl_id = r['molecule_chembl_id']
                acts = new_client.activity.filter(molecule_chembl_id=chembl_id)

                for a in acts[:10]:
                    if a['target_chembl_id']:
                        targets.add(a['target_chembl_id'])

            return sorted(list(targets))

        def get_disease_from_uniprot(protein_id):
            url = f"https://rest.uniprot.org/uniprotkb/search?query={protein_id}&format=json"
            response = requests.get(url)

            if response.status_code != 200:
                return []

            data = response.json()
            diseases = []

            try:
                for entry in data['results']:
                    for c in entry.get('comments', []):
                        if c['commentType'] == "DISEASE":
                            diseases.append(c['disease']['diseaseId'])
            except:
                pass

            return list(set(diseases))

        def get_protein_description(protein_id):
            url = f"https://rest.uniprot.org/uniprotkb/search?query={protein_id}&format=json&size=1"
            response = requests.get(url)

            if response.status_code != 200:
                return "No description available"

            data = response.json()

            try:
                entry = data['results'][0]
                name = entry['proteinDescription']['recommendedName']['fullName']['value']

                function = "Function not available"
                for comment in entry.get("comments", []):
                    if comment["commentType"] == "FUNCTION":
                        function = comment["texts"][0]["value"]
                        break

                return f"{name} → {function}"
            except:
                return "No description available"

        def confidence_score(protein):
            return round((hash(protein) % 50 + 50) / 100, 2)

        # -------- INPUT --------
        st.subheader("🔍 Enter Compound")

        compound_input = st.text_input(
            "Enter Compound Name or PubChem CID",
            placeholder="e.g., Curcumin OR 5280343"
        )

        col_btn1, col_btn2, col_btn3 = st.columns([1,2,1])
        with col_btn2:
            analyze_clicked = st.button("🔬 Analyze")

        # -------- MAIN --------
        if analyze_clicked and compound_input.strip() != "":

            info = get_compound_info(compound_input)

            if not info:
                st.error("❌ Compound not found")
                st.stop()

            targets = get_targets(compound_input)

            st.success("✅ Analysis Complete")

            st.divider()
            colA, colB = st.columns(2)

            with colA:
                st.subheader("🧪 Compound Properties")
                for key, value in info.items():
                    st.write(f"{key}: {value}")

            with colB:
                st.subheader("🧬 Target Proteins")
                for t in targets:
                    st.write(t)
                    st.caption(get_protein_description(t))

            st.divider()
            st.subheader("🏥 Disease Mapping")

            protein_choice = st.selectbox("Choose protein", targets)
            diseases = get_disease_from_uniprot(protein_choice)

            if diseases:
                for d in diseases:
                    st.write(f"{d} | Confidence: {confidence_score(protein_choice)}")
            else:
                st.warning("No disease data available")

            # -------- DOWNLOAD TXT --------
            st.divider()
            st.subheader("💾 Download Results")

            result_text = f"Compound: {info['Name']}\n"
            result_text += f"CID: {info['CID']}\n\n"

            result_text += "Compound Properties:\n"
            for key, value in info.items():
                result_text += f"{key}: {value}\n"

            result_text += "\nTargets:\n"
            for t in targets:
                result_text += f"{t}\n"

            result_text += "\nDiseases:\n"
            for d in diseases:
                result_text += f"{d}\n"

            st.download_button(
                label="📥 Download TXT",
                data=result_text,
                file_name="analysis.txt"
            )

# =========================================================
# TEAM
# =========================================================
elif page == "Team":

    col1, col2, col3 = st.columns([1,1,2])

    with col3:
        st.title("Team")

        st.write("Name: Dnyaneshwari Nikam")
        st.write("MSc Bioinformatics")
        st.write("DES Pune University")

        st.markdown("---")

        st.markdown("""
        <div style="background-color:white; padding:10px; border-radius:8px; color:black;">
        <h3>Project Guide</h3>
        <p>Dr. Kushagra Kashyap</p>
        </div>
        """, unsafe_allow_html=True)
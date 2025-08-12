# Sistema de Nutrigenética - Medicina Personalizada
# Autor: Sistema de apoio ao estudo de bioinformática
# Versão: 1.0

import streamlit as st
import sqlite3
import hashlib
import pandas as pd
from datetime import datetime, date
import plotly.express as px
import plotly.graph_objects as go

# ==================== CONFIGURAÇÃO DO BANCO DE DADOS ====================

class DatabaseManager:
    """
    Classe responsável por gerenciar todas as operações do banco de dados SQLite.
    Implementa o padrão Singleton para garantir uma única conexão.
    """
    
    def __init__(self, db_path="nutrigenetica.db"):
        self.db_path = db_path
        self.init_database()
    
    def get_connection(self):
        """Estabelece conexão com o banco de dados"""
        return sqlite3.connect(self.db_path)
    
    def init_database(self):
        """
        Inicializa o banco de dados criando todas as tabelas necessárias.
        Executa apenas uma vez quando o sistema é iniciado.
        """
        conn = self.get_connection()
        cursor = conn.cursor()
        
        # Tabela de usuários - Sistema de autenticação
        cursor.execute('''
        CREATE TABLE IF NOT EXISTS usuarios (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
        ''')
        
        # Tabela de genes - Informações básicas dos genes estudados
        cursor.execute('''
        CREATE TABLE IF NOT EXISTS genes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            gene_symbol TEXT UNIQUE NOT NULL,
            gene_name TEXT NOT NULL,
            gene_description TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
        ''')
        
        # Tabela de marcadores - SNPs com níveis de evidência
        cursor.execute('''
        CREATE TABLE IF NOT EXISTS marcadores (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            gene_id INTEGER NOT NULL,
            snp_id TEXT UNIQUE NOT NULL,
            variant TEXT NOT NULL,
            description TEXT,
            evidence_level TEXT NOT NULL CHECK(evidence_level IN ('+++', '++', '+', 'Nenhum')),
            clinical_significance TEXT,
            reference_studies TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (gene_id) REFERENCES genes (id)
        )
        ''')
        
        # Tabela de pacientes
        cursor.execute('''
        CREATE TABLE IF NOT EXISTS pacientes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            cpf TEXT UNIQUE,
            birth_date DATE,
            gender TEXT CHECK(gender IN ('M', 'F', 'Outro')),
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
        ''')
        
        # Tabela de resultados dos pacientes
        cursor.execute('''
        CREATE TABLE IF NOT EXISTS resultados_pacientes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            patient_id INTEGER NOT NULL,
            marker_id INTEGER NOT NULL,
            genotype_result TEXT NOT NULL,
            clinical_interpretation TEXT,
            risk_level TEXT CHECK(risk_level IN ('Alto', 'Moderado', 'Baixo', 'Normal')),
            recommendations TEXT,
            test_date DATE DEFAULT CURRENT_DATE,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (patient_id) REFERENCES pacientes (id),
            FOREIGN KEY (marker_id) REFERENCES marcadores (id)
        )
        ''')
        
        # Criar usuário admin padrão se não existir
        self.create_default_admin()
        
        conn.commit()
        conn.close()
    
    def create_default_admin(self):
        """Cria usuário administrador padrão"""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        # Verificar se já existe admin
        cursor.execute("SELECT id FROM usuarios WHERE username = 'admin'")
        if not cursor.fetchone():
            admin_password = self.hash_password("admin123")
            cursor.execute(
                "INSERT INTO usuarios (username, password_hash) VALUES (?, ?)",
                ("admin", admin_password)
            )
            conn.commit()
        
        conn.close()
    
    @staticmethod
    def hash_password(password):
        """Gera hash SHA256 da senha para armazenamento seguro"""
        return hashlib.sha256(password.encode()).hexdigest()

# ==================== SISTEMA DE AUTENTICAÇÃO ====================

class AuthManager:
    """Gerencia autenticação de usuários"""
    
    def __init__(self, db_manager):
        self.db = db_manager
    
    def authenticate(self, username, password):
        """
        Verifica credenciais do usuário
        Retorna True se autenticado com sucesso
        """
        conn = self.db.get_connection()
        cursor = conn.cursor()
        
        password_hash = self.db.hash_password(password)
        cursor.execute(
            "SELECT id FROM usuarios WHERE username = ? AND password_hash = ?",
            (username, password_hash)
        )
        
        result = cursor.fetchone()
        conn.close()
        
        return result is not None
    
    def create_user(self, username, password):
        """Cria novo usuário no sistema"""
        conn = self.db.get_connection()
        cursor = conn.cursor()
        
        try:
            password_hash = self.db.hash_password(password)
            cursor.execute(
                "INSERT INTO usuarios (username, password_hash) VALUES (?, ?)",
                (username, password_hash)
            )
            conn.commit()
            return True
        except sqlite3.IntegrityError:
            return False  # Usuário já existe
        finally:
            conn.close()

# ==================== OPERAÇÕES DE DADOS ====================

class DataManager:
    """Gerencia operações CRUD para genes, marcadores e pacientes"""
    
    def __init__(self, db_manager):
        self.db = db_manager
    
    # ---- GENES ----
    def add_gene(self, gene_symbol, gene_name, description=""):
        """Adiciona novo gene ao banco de dados"""
        conn = self.db.get_connection()
        cursor = conn.cursor()
        
        try:
            cursor.execute(
                "INSERT INTO genes (gene_symbol, gene_name, gene_description) VALUES (?, ?, ?)",
                (gene_symbol.upper(), gene_name, description)
            )
            conn.commit()
            return True
        except sqlite3.IntegrityError:
            return False
        finally:
            conn.close()
    
    def get_genes(self):
        """Retorna todos os genes cadastrados"""
        conn = self.db.get_connection()
        cursor = conn.cursor()
        
        cursor.execute("SELECT id, gene_symbol, gene_name, gene_description FROM genes ORDER BY gene_symbol")
        genes = cursor.fetchall()
        conn.close()
        
        return genes
    
    # ---- MARCADORES ----
    def add_marker(self, gene_id, snp_id, variant, description, evidence_level, clinical_significance, studies):
        """Adiciona novo marcador SNP"""
        conn = self.db.get_connection()
        cursor = conn.cursor()
        
        try:
            cursor.execute('''
                INSERT INTO marcadores 
                (gene_id, snp_id, variant, description, evidence_level, clinical_significance, reference_studies)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            ''', (gene_id, snp_id.upper(), variant, description, evidence_level, clinical_significance, studies))
            conn.commit()
            return True
        except sqlite3.IntegrityError:
            return False
        finally:
            conn.close()
    
    def get_markers(self):
        """Retorna todos os marcadores com informações do gene"""
        conn = self.db.get_connection()
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT m.id, g.gene_symbol, m.snp_id, m.variant, m.description, 
                   m.evidence_level, m.clinical_significance
            FROM marcadores m
            JOIN genes g ON m.gene_id = g.id
            ORDER BY g.gene_symbol, m.snp_id
        ''')
        
        markers = cursor.fetchall()
        conn.close()
        
        return markers
    
    def get_marker_details(self, marker_id):
        """Retorna detalhes completos de um marcador específico"""
        conn = self.db.get_connection()
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT m.*, g.gene_symbol, g.gene_name
            FROM marcadores m
            JOIN genes g ON m.gene_id = g.id
            WHERE m.id = ?
        ''', (marker_id,))
        
        marker = cursor.fetchone()
        conn.close()
        
        return marker
    
    # ---- PACIENTES ----
    def add_patient(self, name, cpf, birth_date, gender):
        """Adiciona novo paciente"""
        conn = self.db.get_connection()
        cursor = conn.cursor()
        
        try:
            cursor.execute(
                "INSERT INTO pacientes (name, cpf, birth_date, gender) VALUES (?, ?, ?, ?)",
                (name, cpf, birth_date, gender)
            )
            conn.commit()
            patient_id = cursor.lastrowid
            return patient_id
        except sqlite3.IntegrityError:
            return None
        finally:
            conn.close()
    
    def get_patients(self):
        """Retorna todos os pacientes"""
        conn = self.db.get_connection()
        cursor = conn.cursor()
        
        cursor.execute("SELECT id, name, cpf, birth_date, gender FROM pacientes ORDER BY name")
        patients = cursor.fetchall()
        conn.close()
        
        return patients
    
    # ---- RESULTADOS ----
    def add_patient_result(self, patient_id, marker_id, genotype, interpretation, risk_level, recommendations):
        """Adiciona resultado de teste genético para paciente"""
        conn = self.db.get_connection()
        cursor = conn.cursor()
        
        cursor.execute('''
            INSERT INTO resultados_pacientes 
            (patient_id, marker_id, genotype_result, clinical_interpretation, risk_level, recommendations)
            VALUES (?, ?, ?, ?, ?, ?)
        ''', (patient_id, marker_id, genotype, interpretation, risk_level, recommendations))
        
        conn.commit()
        result_id = cursor.lastrowid
        conn.close()
        
        return result_id
    
    def get_patient_results(self, patient_id):
        """Retorna todos os resultados de um paciente"""
        conn = self.db.get_connection()
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT rp.*, g.gene_symbol, m.snp_id, m.variant, m.evidence_level, 
                   m.clinical_significance, p.name as patient_name
            FROM resultados_pacientes rp
            JOIN marcadores m ON rp.marker_id = m.id
            JOIN genes g ON m.gene_id = g.id
            JOIN pacientes p ON rp.patient_id = p.id
            WHERE rp.patient_id = ?
            ORDER BY rp.test_date DESC
        ''', (patient_id,))
        
        results = cursor.fetchall()
        conn.close()
        
        return results

# ==================== INTERFACE STREAMLIT ====================

def init_session_state():
    """Inicializa variáveis de sessão do Streamlit"""
    if 'authenticated' not in st.session_state:
        st.session_state.authenticated = False
    if 'username' not in st.session_state:
        st.session_state.username = ""

def login_page():
    """Interface de login do sistema"""
    st.title("🧬 Sistema de Nutrigenética")
    st.subheader("Medicina Personalizada - Login")
    
    col1, col2, col3 = st.columns([1, 2, 1])
    
    with col2:
        with st.form("login_form"):
            st.markdown("### Acesso ao Sistema")
            username = st.text_input("Usuário")
            password = st.text_input("Senha", type="password")
            login_button = st.form_submit_button("Entrar")
            
            if login_button:
                if auth.authenticate(username, password):
                    st.session_state.authenticated = True
                    st.session_state.username = username
                    st.success("Login realizado com sucesso!")
                    st.rerun()
                else:
                    st.error("Usuário ou senha inválidos!")
        
        st.markdown("---")
        st.info("**Usuário padrão:** admin | **Senha:** admin123")

def main_app():
    """Interface principal da aplicação"""
    st.sidebar.title(f"👋 Olá, {st.session_state.username}")
    
    # Menu lateral
    menu_options = [
        "📊 Dashboard",
        "🧬 Gerenciar Genes",
        "📍 Gerenciar Marcadores",
        "👤 Gerenciar Pacientes",
        "🧪 Resultados de Testes",
        "📈 Relatórios"
    ]
    
    choice = st.sidebar.selectbox("Navegação", menu_options)
    
    if st.sidebar.button("Logout"):
        st.session_state.authenticated = False
        st.session_state.username = ""
        st.rerun()
    
    # Conteúdo principal baseado na escolha do menu
    if choice == "📊 Dashboard":
        dashboard_page()
    elif choice == "🧬 Gerenciar Genes":
        manage_genes_page()
    elif choice == "📍 Gerenciar Marcadores":
        manage_markers_page()
    elif choice == "👤 Gerenciar Pacientes":
        manage_patients_page()
    elif choice == "🧪 Resultados de Testes":
        test_results_page()
    elif choice == "📈 Relatórios":
        reports_page()

def dashboard_page():
    """Página principal com estatísticas do sistema"""
    st.title("📊 Dashboard - Sistema de Nutrigenética")
    
    # Estatísticas gerais
    genes = data_manager.get_genes()
    markers = data_manager.get_markers()
    patients = data_manager.get_patients()
    
    col1, col2, col3 = st.columns(3)
    
    with col1:
        st.metric("Genes Cadastrados", len(genes))
    
    with col2:
        st.metric("Marcadores SNP", len(markers))
    
    with col3:
        st.metric("Pacientes", len(patients))
    
    st.markdown("---")
    
    # Gráfico de distribuição de níveis de evidência
    if markers:
        evidence_levels = [marker[5] for marker in markers]
        evidence_count = pd.Series(evidence_levels).value_counts()
        
        col1, col2 = st.columns(2)
        
        with col1:
            st.subheader("Distribuição dos Níveis de Evidência")
            fig = px.pie(
                values=evidence_count.values,
                names=evidence_count.index,
                title="Marcadores por Nível de Evidência"
            )
            st.plotly_chart(fig, use_container_width=True)
        
        with col2:
            st.subheader("Marcadores por Gene")
            gene_count = pd.Series([marker[1] for marker in markers]).value_counts().head(10)
            fig = px.bar(
                x=gene_count.values,
                y=gene_count.index,
                orientation='h',
                title="Top 10 Genes com Mais Marcadores"
            )
            st.plotly_chart(fig, use_container_width=True)

def manage_genes_page():
    """Página para gerenciar genes"""
    st.title("🧬 Gerenciamento de Genes")
    
    tab1, tab2 = st.tabs(["Adicionar Gene", "Genes Cadastrados"])
    
    with tab1:
        st.subheader("Cadastrar Novo Gene")
        
        with st.form("add_gene_form"):
            col1, col2 = st.columns(2)
            
            with col1:
                gene_symbol = st.text_input("Símbolo do Gene *", placeholder="Ex: CYP1A2")
            
            with col2:
                gene_name = st.text_input("Nome do Gene *", placeholder="Ex: Cytochrome P450 1A2")
            
            gene_description = st.text_area(
                "Descrição do Gene",
                placeholder="Descreva a função do gene e sua relevância na nutrigenética..."
            )
            
            submit_gene = st.form_submit_button("Cadastrar Gene")
            
            if submit_gene:
                if gene_symbol and gene_name:
                    if data_manager.add_gene(gene_symbol, gene_name, gene_description):
                        st.success(f"Gene {gene_symbol} cadastrado com sucesso!")
                        st.rerun()
                    else:
                        st.error("Gene já existe no banco de dados!")
                else:
                    st.error("Preencha todos os campos obrigatórios!")
    
    with tab2:
        st.subheader("Genes Cadastrados")
        
        genes = data_manager.get_genes()
        if genes:
            df_genes = pd.DataFrame(genes, columns=["ID", "Símbolo", "Nome", "Descrição"])
            st.dataframe(df_genes, use_container_width=True)
        else:
            st.info("Nenhum gene cadastrado ainda.")

def manage_markers_page():
    """Página para gerenciar marcadores SNP"""
    st.title("📍 Gerenciamento de Marcadores SNP")
    
    tab1, tab2 = st.tabs(["Adicionar Marcador", "Marcadores Cadastrados"])
    
    with tab1:
        st.subheader("Cadastrar Novo Marcador")
        
        genes = data_manager.get_genes()
        if not genes:
            st.warning("Cadastre pelo menos um gene antes de adicionar marcadores!")
            return
        
        with st.form("add_marker_form"):
            # Seleção do gene
            gene_options = {f"{gene[1]} - {gene[2]}": gene[0] for gene in genes}
            selected_gene = st.selectbox("Gene Associado *", options=list(gene_options.keys()))
            
            col1, col2 = st.columns(2)
            
            with col1:
                snp_id = st.text_input("ID do SNP *", placeholder="Ex: rs762551")
                variant = st.text_input("Variante *", placeholder="Ex: A>C")
            
            with col2:
                evidence_level = st.selectbox(
                    "Nível de Evidência *",
                    options=["+++", "++", "+", "Nenhum"],
                    help="+++: Forte evidência, ++: Moderada, +: Fraca, Nenhum: Sem evidência"
                )
            
            description = st.text_area("Descrição do Marcador")
            clinical_significance = st.text_area(
                "Significado Clínico",
                placeholder="Descreva o impacto clínico deste marcador..."
            )
            reference_studies = st.text_area(
                "Estudos de Referência",
                placeholder="Liste os principais estudos que suportam este marcador..."
            )
            
            submit_marker = st.form_submit_button("Cadastrar Marcador")
            
            if submit_marker:
                if snp_id and variant and selected_gene:
                    gene_id = gene_options[selected_gene]
                    if data_manager.add_marker(
                        gene_id, snp_id, variant, description, 
                        evidence_level, clinical_significance, reference_studies
                    ):
                        st.success(f"Marcador {snp_id} cadastrado com sucesso!")
                        st.rerun()
                    else:
                        st.error("Marcador já existe no banco de dados!")
                else:
                    st.error("Preencha todos os campos obrigatórios!")
    
    with tab2:
        st.subheader("Marcadores Cadastrados")
        
        markers = data_manager.get_markers()
        if markers:
            df_markers = pd.DataFrame(
                markers, 
                columns=["ID", "Gene", "SNP ID", "Variante", "Descrição", "Evidência", "Significado Clínico"]
            )
            st.dataframe(df_markers, use_container_width=True)
        else:
            st.info("Nenhum marcador cadastrado ainda.")

def manage_patients_page():
    """Página para gerenciar pacientes"""
    st.title("👤 Gerenciamento de Pacientes")
    
    tab1, tab2 = st.tabs(["Cadastrar Paciente", "Pacientes Cadastrados"])
    
    with tab1:
        st.subheader("Cadastrar Novo Paciente")
        
        with st.form("add_patient_form"):
            col1, col2 = st.columns(2)
            
            with col1:
                patient_name = st.text_input("Nome Completo *")
                cpf = st.text_input("CPF", placeholder="000.000.000-00")
            
            with col2:
                birth_date = st.date_input("Data de Nascimento", max_value=date.today())
                gender = st.selectbox("Gênero", ["M", "F", "Outro"])
            
            submit_patient = st.form_submit_button("Cadastrar Paciente")
            
            if submit_patient:
                if patient_name:
                    patient_id = data_manager.add_patient(patient_name, cpf, birth_date, gender)
                    if patient_id:
                        st.success(f"Paciente {patient_name} cadastrado com ID: {patient_id}")
                        st.rerun()
                    else:
                        st.error("Erro ao cadastrar paciente. Verifique se o CPF já não está cadastrado.")
                else:
                    st.error("Nome do paciente é obrigatório!")
    
    with tab2:
        st.subheader("Pacientes Cadastrados")
        
        patients = data_manager.get_patients()
        if patients:
            df_patients = pd.DataFrame(
                patients,
                columns=["ID", "Nome", "CPF", "Data Nascimento", "Gênero"]
            )
            st.dataframe(df_patients, use_container_width=True)
        else:
            st.info("Nenhum paciente cadastrado ainda.")

def test_results_page():
    """Página para gerenciar resultados de testes"""
    st.title("🧪 Resultados de Testes Genéticos")
    
    tab1, tab2 = st.tabs(["Inserir Resultado", "Consultar Resultados"])
    
    with tab1:
        st.subheader("Inserir Resultado de Teste")
        
        patients = data_manager.get_patients()
        markers = data_manager.get_markers()
        
        if not patients or not markers:
            st.warning("É necessário ter pacientes e marcadores cadastrados!")
            return
        
        with st.form("add_result_form"):
            # Seleção do paciente
            patient_options = {f"{p[1]} (ID: {p[0]})": p[0] for p in patients}
            selected_patient = st.selectbox("Paciente *", options=list(patient_options.keys()))
            
            # Seleção do marcador
            marker_options = {f"{m[1]} - {m[2]} ({m[3]})": m[0] for m in markers}
            selected_marker = st.selectbox("Marcador SNP *", options=list(marker_options.keys()))
            
            col1, col2 = st.columns(2)
            
            with col1:
                genotype = st.text_input("Genótipo Resultado *", placeholder="Ex: AA, AG, GG")
                risk_level = st.selectbox("Nível de Risco", ["Normal", "Baixo", "Moderado", "Alto"])
            
            with col2:
                test_date = st.date_input("Data do Teste", value=date.today())
            
            interpretation = st.text_area(
                "Interpretação Clínica",
                placeholder="Descreva a interpretação clínica baseada no genótipo..."
            )
            
            recommendations = st.text_area(
                "Recomendações",
                placeholder="Recomendações nutricionais e de estilo de vida..."
            )
            
            submit_result = st.form_submit_button("Inserir Resultado")
            
            if submit_result:
                if selected_patient and selected_marker and genotype:
                    patient_id = patient_options[selected_patient]
                    marker_id = marker_options[selected_marker]
                    
                    # Buscar detalhes do marcador para interpretação automática
                    marker_details = data_manager.get_marker_details(marker_id)
                    
                    # Gerar interpretação automática se não fornecida
                    if not interpretation and marker_details:
                        evidence_level = marker_details[5]
                        interpretation = f"Genótipo {genotype} identificado para {marker_details[10]} ({marker_details[2]}). "
                        interpretation += f"Nível de evidência: {evidence_level}. "
                        interpretation += f"Significado clínico: {marker_details[6] or 'A ser determinado'}"
                    
                    result_id = data_manager.add_patient_result(
                        patient_id, marker_id, genotype, interpretation, risk_level, recommendations
                    )
                    
                    if result_id:
                        st.success(f"Resultado inserido com sucesso! ID: {result_id}")
                        st.rerun()
                    else:
                        st.error("Erro ao inserir resultado!")
                else:
                    st.error("Preencha todos os campos obrigatórios!")
    
    with tab2:
        st.subheader("Consultar Resultados por Paciente")
        
        patients = data_manager.get_patients()
        if not patients:
            st.info("Nenhum paciente cadastrado.")
            return
        
        patient_options = {f"{p[1]} (ID: {p[0]})": p[0] for p in patients}
        selected_patient = st.selectbox("Selecione o Paciente:", options=list(patient_options.keys()))
        
        if selected_patient:
            patient_id = patient_options[selected_patient]
            results = data_manager.get_patient_results(patient_id)
            
            if results:
                st.subheader(f"Resultados para {selected_patient}")
                
                for result in results:
                    with st.expander(f"🧬 {result[9]} - {result[10]} ({result[11]}) | Evidência: {result[12]}"):
                        col1, col2 = st.columns(2)
                        
                        with col1:
                            st.write(f"**Genótipo:** {result[3]}")
                            st.write(f"**Nível de Risco:** {result[5]}")
                            st.write(f"**Data do Teste:** {result[7]}")
                        
                        with col2:
                            st.write(f"**Significado Clínico do Marcador:** {result[13] or 'Não informado'}")
                        
                        if result[4]:  # Interpretação clínica
                            st.write("**Interpretação Clínica:**")
                            st.write(result[4])
                        
                        if result[6]:  # Recomendações
                            st.write("**Recomendações:**")
                            st.write(result[6])
            else:
                st.info("Nenhum resultado encontrado para este paciente.")

def reports_page():
    """Página de relatórios e estatísticas"""
    st.title("📈 Relatórios e Estatísticas")
    
    # Buscar dados para relatórios
    genes = data_manager.get_genes()
    markers = data_manager.get_markers()
    patients = data_manager.get_patients()
    
    if not markers:
        st.info("Cadastre marcadores para visualizar relatórios.")
        return
    
    tab1, tab2, tab3 = st.tabs(["Estatísticas Gerais", "Análise de Evidências", "Relatório de Pacientes"])
    
    with tab1:
        st.subheader("Estatísticas do Sistema")
        
        col1, col2, col3, col4 = st.columns(4)
        
        with col1:
            st.metric("Total de Genes", len(genes))
        
        with col2:
            st.metric("Total de Marcadores", len(markers))
        
        with col3:
            st.metric("Total de Pacientes", len(patients))
        
        with col4:
            # Contar resultados totais
            total_results = 0
            for patient in patients:
                results = data_manager.get_patient_results(patient[0])
                total_results += len(results)
            st.metric("Total de Testes", total_results)
        
        # Distribuição de marcadores por gene
        st.subheader("Marcadores por Gene")
        gene_marker_count = {}
        for marker in markers:
            gene = marker[1]
            gene_marker_count[gene] = gene_marker_count.get(gene, 0) + 1
        
        if gene_marker_count:
            df_gene_markers = pd.DataFrame(
                list(gene_marker_count.items()),
                columns=["Gene", "Quantidade de Marcadores"]
            ).sort_values("Quantidade de Marcadores", ascending=False)
            
            fig = px.bar(
                df_gene_markers,
                x="Quantidade de Marcadores",
                y="Gene",
                orientation='h',
                title="Distribuição de Marcadores por Gene"
            )
            fig.update_layout(height=400)
            st.plotly_chart(fig, use_container_width=True)
    
    with tab2:
        st.subheader("Análise dos Níveis de Evidência")
        
        # Contar níveis de evidência
        evidence_count = {}
        for marker in markers:
            evidence = marker[5]
            evidence_count[evidence] = evidence_count.get(evidence, 0) + 1
        
        if evidence_count:
            col1, col2 = st.columns(2)
            
            with col1:
                # Gráfico de pizza
                fig_pie = px.pie(
                    values=list(evidence_count.values()),
                    names=list(evidence_count.keys()),
                    title="Distribuição dos Níveis de Evidência"
                )
                st.plotly_chart(fig_pie, use_container_width=True)
            
            with col2:
                # Tabela detalhada
                st.subheader("Detalhamento por Evidência")
                df_evidence = pd.DataFrame(
                    list(evidence_count.items()),
                    columns=["Nível", "Quantidade"]
                )
                
                # Adicionar descrição dos níveis
                evidence_description = {
                    "+++": "Evidência Forte",
                    "++": "Evidência Moderada", 
                    "+": "Evidência Fraca",
                    "Nenhum": "Sem Evidência"
                }
                
                df_evidence["Descrição"] = df_evidence["Nível"].map(evidence_description)
                st.dataframe(df_evidence, use_container_width=True)
        
        # Lista de marcadores por nível de evidência
        st.subheader("Marcadores por Nível de Evidência")
        
        evidence_filter = st.selectbox(
            "Filtrar por nível de evidência:",
            options=["Todos"] + list(set([marker[5] for marker in markers]))
        )
        
        filtered_markers = markers
        if evidence_filter != "Todos":
            filtered_markers = [m for m in markers if m[5] == evidence_filter]
        
        df_filtered = pd.DataFrame(
            filtered_markers,
            columns=["ID", "Gene", "SNP ID", "Variante", "Descrição", "Evidência", "Significado Clínico"]
        )
        st.dataframe(df_filtered, use_container_width=True)
    
    with tab3:
        st.subheader("Relatório de Pacientes")
        
        if not patients:
            st.info("Nenhum paciente cadastrado.")
            return
        
        # Estatísticas por paciente
        patient_stats = []
        for patient in patients:
            results = data_manager.get_patient_results(patient[0])
            
            risk_levels = [r[5] for r in results if r[5]]
            risk_count = {
                "Alto": risk_levels.count("Alto"),
                "Moderado": risk_levels.count("Moderado"), 
                "Baixo": risk_levels.count("Baixo"),
                "Normal": risk_levels.count("Normal")
            }
            
            patient_stats.append({
                "Paciente": patient[1],
                "ID": patient[0],
                "Total de Testes": len(results),
                "Risco Alto": risk_count["Alto"],
                "Risco Moderado": risk_count["Moderado"],
                "Risco Baixo": risk_count["Baixo"],
                "Normal": risk_count["Normal"]
            })
        
        if patient_stats:
            df_patient_stats = pd.DataFrame(patient_stats)
            st.dataframe(df_patient_stats, use_container_width=True)
            
            # Gráfico de distribuição de riscos
            if any(p["Total de Testes"] > 0 for p in patient_stats):
                risk_totals = {
                    "Alto": sum(p["Risco Alto"] for p in patient_stats),
                    "Moderado": sum(p["Risco Moderado"] for p in patient_stats),
                    "Baixo": sum(p["Risco Baixo"] for p in patient_stats),
                    "Normal": sum(p["Normal"] for p in patient_stats)
                }
                
                fig = px.bar(
                    x=list(risk_totals.keys()),
                    y=list(risk_totals.values()),
                    title="Distribuição Geral dos Níveis de Risco",
                    labels={"x": "Nível de Risco", "y": "Quantidade de Testes"}
                )
                st.plotly_chart(fig, use_container_width=True)

# ==================== EXECUÇÃO PRINCIPAL ====================

def main():
    """Função principal da aplicação"""
    
    # Configuração da página
    st.set_page_config(
        page_title="Sistema de Nutrigenética",
        page_icon="🧬",
        layout="wide",
        initial_sidebar_state="expanded"
    )
    
    # CSS customizado para melhorar a aparência
    st.markdown("""
    <style>
    .main {
        padding-top: 2rem;
    }
    .stMetric {
        background-color: #f0f2f6;
        border: 1px solid #d1d5db;
        border-radius: 0.5rem;
        padding: 1rem;
    }
    .stExpander {
        border: 1px solid #e5e7eb;
        border-radius: 0.5rem;
    }
    </style>
    """, unsafe_allow_html=True)
    
    # Inicializar componentes do sistema
    global db_manager, auth, data_manager
    
    db_manager = DatabaseManager()
    auth = AuthManager(db_manager)
    data_manager = DataManager(db_manager)
    
    # Inicializar estado da sessão
    init_session_state()
    
    # Verificar autenticação
    if not st.session_state.authenticated:
        login_page()
    else:
        main_app()

# Executar aplicação apenas se for o arquivo principal
if __name__ == "__main__":
    main()
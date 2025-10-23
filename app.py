# app.py
import streamlit as st
from utility.agent import run_agent
import time

# Page configuration
st.set_page_config(
    page_title="Agen Wawasan Kualitatif",
    layout="centered"
)

# Title and description
st.title("Agen Wawasan Kualitatif")
st.markdown("**Agentic RAG untuk Analisis Komentar Review Kinerja**")
st.caption("Masukkan pertanyaan kualitatif untuk mendapatkan analisis mendalam")

# Input section
st.markdown("Masukkan Pertanyaan")
pertanyaan = st.text_area(
    "",
    placeholder="Contoh: Apa masalah utama di tim Teknik?",
    height=100,
    help="Tanyakan tentang masalah, tema, atau tantangan di departemen tertentu"
)

# Submit button
if st.button("Analisis Sekarang", type="primary", use_container_width=True):
    if not pertanyaan.strip():
        st.warning("Silakan masukkan pertanyaan terlebih dahulu!")
    else:
        # Create loading animation
        with st.spinner("Sedang menganalisis..."):
            # Add progress bar
            progress_bar = st.progress(0)
            status_text = st.empty()
            
            # Simulate progress steps
            steps = [
                "Memuat data dari CSV...",
                "Menganalisis pertanyaan...", 
                "Mencari komentar relevan...",
                "Memproses dengan AI...",
                "Menyusun hasil analisis..."
            ]
            
            for i, step in enumerate(steps):
                progress_bar.progress((i + 1) / len(steps))
                status_text.text(step)
                time.sleep(0.5)  # Small delay for animation effect
            
            # Run the actual agent with time tracking
            try:
                start_time = time.time()
                hasil = run_agent(pertanyaan, csv_folder="data")
                end_time = time.time()
                
                # Calculate execution time
                execution_time = end_time - start_time
                minutes = int(execution_time // 60)
                seconds = execution_time % 60
                
                # Clear progress indicators
                progress_bar.empty()
                status_text.empty()
                
                # Display results with timing info
                st.success("Analisis Selesai!")
                
                # Show execution time
                if minutes > 0:
                    st.info(f"{minutes} : {seconds:.1f}")
                else:
                    st.info(f"{seconds:.1f} detik")
                
                st.markdown("### Hasil Analisis")
                st.markdown("---")
                st.write(hasil)
                
            except Exception as e:
                st.error(f"Terjadi kesalahan: {str(e)}")
                st.info("Pastikan Ollama sudah berjalan dengan perintah: `ollama serve`")

# Sidebar information
#     st.markdown("### ℹ️ Informasi")
#     st.markdown("""
#     **Cara Penggunaan:**
#     1. Masukkan pertanyaan kualitatif
#     2. Klik tombol "Analisis Sekarang"
#     3. Tunggu proses selesai
#     4. Lihat hasil analisis
    
#     **Contoh Pertanyaan:**
#     - Apa masalah utama di tim Teknik?
#     - Bagaimana performa tim Marketing?
#     - Tantangan apa yang dihadapi tim HR?
#     """)
    
#     st.markdown("### 🔧 Prasyarat")
#     st.markdown("""
#     - Ollama harus berjalan
#     - Model LLM sudah di-download
#     - File CSV tersedia di folder `data/`
#     """)

# Footer
st.markdown("---")


import os
import sys
import stat
import time
import shutil
import subprocess
import threading
from datetime import datetime, timedelta

# --- AJUSTE PARA O PYTHON 3.14 ---
try:
    import audioop
except ImportError:
    try:
        import audioop_lts as audioop
        sys.modules['audioop'] = audioop
    except ImportError:
        pass

# === CAMINHO ABSOLUTO AJUSTADO COM O ESPAÇO INVISÍVEL ===
PASTA_RAIZ = r"C:\Users\JUSCIANO PASCOA\Desktop\Leitor_PI\SHAZ\RÁDIOS - FORTALEZA"
ARQUIVO_PARAMETROS = os.path.join(PASTA_RAIZ, "PARAMETROS_RADIOS .txt")

def ler_parametros():
    """ Lê o arquivo TXT e monta uma lista de dicionários com as configurações de cada rádio """
    if not os.path.exists(ARQUIVO_PARAMETROS):
        print(f"❌ Erro crítico: Arquivo de configuração não encontrado em:\n   {ARQUIVO_PARAMETROS}\n")
        return []

    radios = []
    radio_atual = {}

    with open(ARQUIVO_PARAMETROS, "r", encoding="utf-8") as f:
        linhas = f.readlines()

    for linha in linhas:
        linha = linha.strip()
        if not linha:
            continue

        if ":" in linha:
            chave, valor = linha.split(":", 1)
            chave = chave.strip().upper()
            valor = valor.strip()

            if "NOME DA RÁDIO" in chave or "NOME DA RADIO" in chave:
                if "nome" in radio_atual and radio_atual["nome"]:
                    radios.append(radio_atual)
                    radio_atual = {}
                radio_atual["nome"] = valor
            elif "LINK DE STREMING" in chave or "LINK DE STREAMING" in chave:
                radio_atual["link"] = valor
            elif "QUALIDADE DE GRAVAÇÃO" in chave or "QUALIDADE" in chave:
                radio_atual["qualidade"] = valor.lower().replace("k", "") + "k"
            elif "DURAÇÃO" in chave or "DURACAO" in chave:
                radio_atual["duracao"] = int(valor)
            elif "TEMPO DE ARQUIVO" in chave:
                radio_atual["retencao_dias"] = int(valor)

    if radio_atual and "nome" in radio_atual:
        radios.append(radio_atual)

    radios_validas = []
    for r in list(radios):
        if all(k in r for k in ["nome", "link", "qualidade", "duracao", "retencao_dias"]):
            radios_validas.append(r)

    return radios_validas

def remover_somente_leitura(func, caminho, exc_info):
    """ Remove atributo 'Somente Leitura' do Windows/OneDrive e tenta apagar novamente """
    try:
        os.chmod(caminho, stat.S_IWRITE)
        func(caminho)
    except Exception:
        pass

def limpar_audios_antigos(pasta_radio, dias_retencao, nome_radio):
    """ Verifica e apaga pastas antigas em segundo plano sem jamais interromper a gravação """
    # Aguarda 10s na inicialização para não concorrer com o arranque dos motores de gravação
    time.sleep(10)

    while True:
        try:
            hoje = datetime.now().date()
            data_limite = hoje - timedelta(days=dias_retencao)

            if os.path.exists(pasta_radio):
                for subpasta in os.listdir(pasta_radio):
                    caminho_subpasta = os.path.join(pasta_radio, subpasta)
                    
                    if os.path.isdir(caminho_subpasta):
                        try:
                            data_pasta = datetime.strptime(subpasta.strip(), "%d-%m-%Y").date()
                            
                            if data_pasta <= data_limite:
                                # Remove permissões de somente leitura recursivamente antes de apagar
                                for raiz, dirs, arquivos in os.walk(caminho_subpasta):
                                    for d in dirs:
                                        try:
                                            os.chmod(os.path.join(raiz, d), stat.S_IWRITE)
                                        except Exception:
                                            pass
                                    for a in arquivos:
                                        try:
                                            os.chmod(os.path.join(raiz, a), stat.S_IWRITE)
                                        except Exception:
                                            pass
                                
                                try:
                                    os.chmod(caminho_subpasta, stat.S_IWRITE)
                                except Exception:
                                    pass

                                shutil.rmtree(caminho_subpasta, onerror=remover_somente_leitura)
                                
                                if not os.path.exists(caminho_subpasta):
                                    print(f"🧹 [{nome_radio}] Limpeza automática: Pasta antiga '{subpasta}' removida (Limite: {dias_retencao} dias).")
                                else:
                                    print(f"⚠️ [{nome_radio}] Pasta '{subpasta}' parcialmente travada pelo Windows/OneDrive (gravação segue normal).")
                        except ValueError:
                            # Ignora pastas que não sejam datas (DD-MM-AAAA)
                            pass
                        except Exception:
                            # Qualquer falha pontual em uma pasta é ignorada para não afetar o loop
                            pass
                            
        except Exception:
            pass
            
        # Verifica novamente a cada 30 minutos (1800 segundos)
        time.sleep(1800)

def aguardar_sincronismo_relogio(nome_radio, duracao_segundos):
    """ Sincroniza rigidamente nos múltiplos da duração configurada (ex: 180s = 3 min) """
    agora = datetime.now()
    
    if duracao_segundos >= 60 and duracao_segundos % 60 == 0:
        bloco_min = duracao_segundos // 60
        if agora.minute % bloco_min == 0 and agora.second == 0:
            return
        minutos_passados = agora.minute % bloco_min
        segundos_passados = (minutos_passados * 60) + agora.second
        segundos_para_esperar = duracao_segundos - segundos_passados
    else:
        segundos_totais_dia = agora.hour * 3600 + agora.minute * 60 + agora.second
        resto = segundos_totais_dia % duracao_segundos
        if resto == 0:
            return
        segundos_para_esperar = duracao_segundos - resto

    proxima_execucao = agora + timedelta(seconds=segundos_para_esperar)
    print(f"⏳ [{nome_radio}] Sincronizando... Próximo bloco às {proxima_execucao.strftime('%H:%M:%S')} (Faltam {int(segundos_para_esperar)}s)")
    time.sleep(segundos_para_esperar)

def gravar_radio(config):
    nome = config["nome"]
    link = config["link"]
    qualidade = config["qualidade"]
    duracao = config["duracao"]
    dias_retencao = config["retencao_dias"]
    pasta_mae_radio = os.path.join(PASTA_RAIZ, nome)
    
    # Thread independente para limpeza automática
    threading.Thread(target=limpar_audios_antigos, args=(pasta_mae_radio, dias_retencao, nome), daemon=True).start()

    while True:
        try:
            aguardar_sincronismo_relogio(nome, duracao)
            agora = datetime.now()
            data_str = agora.strftime('%d-%m-%Y')
            hora_str = agora.strftime('%Hh%Mm%Ss')
            
            pasta_do_dia = os.path.join(pasta_mae_radio, data_str)
            os.makedirs(pasta_do_dia, exist_ok=True)

            nome_arquivo = f"{data_str} - {hora_str} - {nome}.mp3"
            caminho_final_audio = os.path.join(pasta_do_dia, nome_arquivo)

            print(f"🔴 [{nome}] Gravando bloco cravado das {agora.strftime('%H:%M:%S')} | Qualidade: {qualidade}")

            comando = [
                'ffmpeg', '-y', 
                '-timeout', '15000000',      # Timeout de conexão interna do FFmpeg (15s)
                '-rw_timeout', '15000000',   # Timeout de leitura de pacotes do streaming (15s)
                '-i', link,
                '-t', str(duracao), 
                '-ab', qualidade, 
                '-ar', '44100', 
                caminho_final_audio
            ]
            
            processo = subprocess.Popen(comando, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            
            try:
                processo.communicate(timeout=duracao + 15)
            except subprocess.TimeoutExpired:
                print(f"⚠️ [{nome}] DETECTADO TRAVAMENTO DE SINAL. Forçando encerramento do processo e reiniciando motor...")
                processo.kill()
                processo.communicate()
                
        except Exception as e:
            print(f"❌ [{nome}] Erro crítico no motor: {e}. Reiniciando em 5 segundos...")
            time.sleep(5)

if __name__ == "__main__":
    print("==============================================")
    print("      OPECKSON - SISTEMA DE CENSURA MULTI     ")
    print("   Sincronismo Rígido e Limpeza Automática    ")
    print("==============================================")
    
    lista_radios = ler_parametros()
    
    if not lista_radios:
        print("\n❌ ERRO CRÍTICO DE INICIALIZAÇÃO:")
        print("Nenhuma rádio válida foi carregada. Verifique a grafia dos blocos no TXT.")
        print("\n==============================================")
        input("\nPressione ENTER para fechar...")
        sys.exit(1)

    print(f"▶️ Sucesso! {len(lista_radios)} rádios carregadas:\n")
    for r in lista_radios:
        print(f"   • {r['nome']} | Bloco: {r['duracao']}s | Retenção: {r['retencao_dias']} dias")
    print("\nIniciando os motores...\n")

    for radio_config in lista_radios:
        t = threading.Thread(target=gravar_radio, args=(radio_config,))
        t.daemon = True
        t.start()

    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        print("\n🛑 Sistema encerrado.")
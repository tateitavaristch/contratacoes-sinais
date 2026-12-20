import sys, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parents[1] / "src"))
from contratacoes_sinais.engine import analyze, normalize, LIM_II

def item(**kw):
    base = {"numero_controle_pncp": "X-1-1/2026", "orgao_cnpj": "00000000000100",
            "orgao": "Órgão Teste", "unidade": "U1", "uf": "DF",
            "modalidade_codigo": 5, "modalidade": "Pregão - Eletrônico",
            "amparo_legal": None, "objeto": "Aquisição de material de escritório",
            "valor_estimado": 100000.0, "valor_homologado": 90000.0, "valor": 90000.0,
            "data_publicacao": "2026-12-01", "data_encerramento_proposta": "2026-12-20",
            "existe_resultado": True}
    base.update(kw); return base

class TestSinais(unittest.TestCase):
    def regras(self, itens): return [s["regra"] for s in analyze(itens)]
    def test_caso_limpo_sem_sinal(self):
        self.assertEqual(self.regras([item()]), [])
    def test_dispensa_perto_do_limite(self):
        v = LIM_II * 0.95
        self.assertIn("dispensa-perto-do-limite",
            self.regras([item(modalidade_codigo=6, modalidade="Dispensa", valor=v, valor_homologado=v)]))
    def test_fracionamento_aparente(self):
        lote = [item(modalidade_codigo=6, modalidade="Dispensa", valor=30000.0,
                     valor_homologado=30000.0, numero_controle_pncp=f"X-1-{n}/2026",
                     data_publicacao=f"2026-12-{n:02d}",
                     objeto="Aquisição de material de escritório e papelaria") for n in (1, 5, 9)]
        self.assertIn("fracionamento-aparente", self.regras(lote))
    def test_prazo_curto(self):
        self.assertIn("prazo-proposta-curto",
            self.regras([item(data_encerramento_proposta="2026-12-05")]))
    def test_homologado_acima(self):
        self.assertIn("homologado-acima-do-estimado",
            self.regras([item(valor_homologado=130000.0, valor=130000.0)]))
    def test_inexigibilidade_alta(self):
        self.assertIn("inexigibilidade-valor-alto",
            self.regras([item(modalidade_codigo=7, modalidade="Inexigibilidade",
                              valor=2_000_000.0, valor_homologado=2_000_000.0)]))
    def test_qualidade_registro(self):
        self.assertIn("qualidade-do-registro",
            self.regras([item(valor_estimado=None, valor_homologado=None, valor=None)]))
    def test_normalize_descarta_campos_pessoais(self):
        bruto = {"numeroControlePNCP": "Y", "orgaoEntidadeCnpj": "1",
                 "orgaoEntidadeRazaoSocial": "Órgão", "codigoModalidade": 6,
                 "modalidadeNome": "Dispensa", "objetoCompra": "Teste",
                 "valorTotalEstimado": 10, "dataPublicacaoPncp": "2026-12-01T00:00:00",
                 "campoPessoalQualquer": "não deve passar"}
        n = normalize(bruto)
        self.assertNotIn("campoPessoalQualquer", n)
        self.assertEqual(n["data_publicacao"], "2026-12-01")

if __name__ == "__main__":
    unittest.main()

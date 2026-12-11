import unittest
from unittest.mock import patch
import gerar_m3u as g

class EstadoTests(unittest.TestCase):
    def item(self,status='tocando',url='https://example.org/live.m3u8'):
        return {'id':'canal','name':'Canal de teste','category':'Ao vivo','url':url,'status':status,'attempts':[]}
    def test_remover_apenas_na_sexta_falha(self):
        state,_=g.merge_state({},[self.item()],run_id='inicio')
        for n in range(1,7):
            state,removed=g.merge_state(state,[self.item('inativo')],run_id=str(n))
            self.assertEqual('canal' in state['channels'],n<6)
            self.assertEqual(removed,['canal'] if n==6 else [])
    def test_ativo_zera_falhas(self):
        state,_=g.merge_state({},[self.item()],run_id='0')
        for n in range(5):state,_=g.merge_state(state,[self.item('inativo')],run_id=str(n+1))
        state,_=g.merge_state(state,[self.item()],run_id='retorno')
        self.assertEqual(state['channels']['canal']['failures'],0)
    def test_inconclusivo_nao_apaga_nem_troca_url(self):
        state,_=g.merge_state({},[self.item()],run_id='0')
        for n in range(10):state,_=g.merge_state(state,[self.item('inconclusivo','https://example.org/ruim.m3u8')],run_id=str(n+1))
        self.assertEqual(state['channels']['canal']['failures'],0)
        self.assertEqual(state['channels']['canal']['url'],'https://example.org/live.m3u8')
    def test_catalogo_incompleto_preserva_tudo(self):
        state,_=g.merge_state({},[self.item()],run_id='0')
        self.assertEqual(g.merge_state(state,[self.item('inativo')],complete=False)[0],state)
    def test_apagao_preserva_tudo(self):
        state,_=g.merge_state({},[self.item()],run_id='0')
        self.assertEqual(g.merge_state(state,[self.item('inativo')],freeze=True)[0],state)
    def test_novo_inconclusivo_com_url_mantido(self):
        state,_=g.merge_state({},[self.item('inconclusivo')],run_id='0')
        self.assertIn('canal',state['channels'])
        self.assertNotIn('#EXTINF',g.playlist(state['channels'],True))
    def test_reexecucao_identica_nao_duplica_falha(self):
        state,_=g.merge_state({},[self.item()],run_id='0')
        state,_=g.merge_state(state,[self.item('inativo')],run_id='1')
        state,_=g.merge_state(state,[self.item('inativo')],run_id='1')
        self.assertEqual(state['channels']['canal']['failures'],1)
    def test_novo_ativo_acrescentado(self):
        state,_=g.merge_state({},[self.item()],run_id='0');self.assertIn('canal',state['channels'])
    def test_nome_categoria_e_utf8(self):
        c=self.item();c.update(name='Ação & Notícias',category='Esportes');text=g.playlist({'canal':c})
        self.assertIn('group-title="Esportes"',text);self.assertIn(',Ação & Notícias',text)
        self.assertIn('#EXTSIZE:medium',text);self.assertNotIn('|User-Agent',text)

class ColetaTests(unittest.TestCase):
    def test_lote_curto_nao_interrompe(self):
        responses=[{'items':[{'id':'1'}],'totalCount':2},{'items':[{'id':'2'}],'totalCount':2},{'items':[],'totalCount':2}]
        with patch.object(g,'get_json',side_effect=responses) as req:
            items,audit=g.paginate('channels')
        self.assertEqual(len(items),2);self.assertEqual(req.call_count,3)
    def test_repeticao_faz_falhar(self):
        response={'items':[{'id':'1'}],'totalCount':2}
        with patch.object(g,'get_json',return_value=response):
            with self.assertRaises(RuntimeError):g.paginate('channels')
    def test_total_incompleto_faz_falhar(self):
        with patch.object(g,'get_json',side_effect=[{'items':[{'id':'1'}],'totalCount':2},{'items':[],'totalCount':2}]):
            with self.assertRaises(RuntimeError):g.paginate('channels')
    def test_sem_categoria_nao_inventa_genero(self):
        self.assertEqual(g.category_for({'event':None},{'sidebar_categories':[]}), 'Ao vivo')
    def test_categoria_de_evento_original(self):
        self.assertEqual(g.category_for({'event':{'id':'e'}},{'sidebar_categories':[{'title':'NASCAR Cup Series','subItems':[{'id':'e'}]}]}),'NASCAR Cup Series')
    def test_drm_excluido(self):
        self.assertEqual(g.urls_of({'playerConfig':{'hasDRM':True,'castUrl':'https://example.org/a.m3u8'}}),[])
    def test_alternativas_sem_duplicacao(self):
        self.assertEqual(g.urls_of({'playerConfig':{'castUrl':'https://example.org/a.m3u8','playbackUrls':[{'file':'https://example.org/a.m3u8','priority':1}]}}),['https://example.org/a.m3u8'])

if __name__=='__main__':unittest.main()

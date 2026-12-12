'''
Gera o executável do Breakout com o cx_Freeze.

Uso (no Windows):
    pip install pygame cx_Freeze
    python setup.py build

O executável fica em build/exe.<plataforma>-<versão do python>/
'''

from cx_Freeze import setup, Executable

arquivos=['Imagens','Sons','Config.pck']

setup(
    name='Breakout',
    version='3.0',
    description='Breakout feito com pygame',
    options={'build_exe':{'packages':['pygame'],'include_files':arquivos}},
    executables=[Executable('Breakout.py',base='gui',target_name='Breakout')],
)

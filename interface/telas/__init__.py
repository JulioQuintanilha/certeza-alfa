"""As telas do assistente, na ordem em que aparecem."""

from .abrir import TelaAbrir
from .combinacao import TelaCombinacao
from .fatores import TelaFatores
from .grupos import TelaGrupos
from .inicio import TelaInicio
from .invertidas import TelaInvertidas
from .resultados import TelaResultados

# Etapas do assistente (a tela TelaInicio, "Minhas análises", fica antes delas)
TELAS = [TelaAbrir, TelaGrupos, TelaFatores, TelaInvertidas, TelaCombinacao, TelaResultados]

__all__ = ["TELAS", "TelaInicio", "TelaResultados"]

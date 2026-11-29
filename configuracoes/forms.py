from django import forms
from .models import PreferenciasUsuario, ConfiguracoesSistema


class PreferenciasUsuarioForm(forms.ModelForm):

    class Meta:
        model = PreferenciasUsuario

        fields = [
            'tema',
            'pagina_inicial',
            'confirmar_exclusao',
            'confirmar_saida_produto',
            'confirmar_saida_usuario',
            'notificar_alteracoes',
            'notificacoes_sonoras',
        ]

        widgets = {
            # APARÊNCIA
            'tema': forms.Select(attrs={
                'id': 'selectTema',
                'class': 'select-configuracao',
            }),

            # NAVEGAÇÃO
            'pagina_inicial': forms.Select(attrs={
                'id': 'selectPaginaInicial',
                'class': 'select-configuracao',
            }),

            # CONFIRMAÇÕES
            'confirmar_exclusao': forms.CheckboxInput(attrs={
                'id': 'id_confirmar_exclusao',
            }),
            'confirmar_saida_produto': forms.CheckboxInput(attrs={
                'id': 'id_confirmar_saida_produto',
            }),
            'confirmar_saida_usuario': forms.CheckboxInput(attrs={
                'id': 'id_confirmar_saida_usuario',
            }),

            # NOTIFICAÇÕES
            'notificar_alteracoes': forms.CheckboxInput(attrs={
                'id': 'id_notificar_alteracoes',
            }),
            'notificacoes_sonoras': forms.CheckboxInput(attrs={
                'id': 'id_notificacoes_sonoras',
            }),
        }

class ConfiguracoesSistemaForm(forms.ModelForm):

    LIMITES_INTERVALO = {
        'minutos': (5, 30),
        'horas': (1, 8),
        'dias': (1, 30),
        'meses': (1, 12),
        'anos': (1, 5),
    }

    class Meta:
        model = ConfiguracoesSistema

        fields = [
            'quantidade_minima_estoque',
            'alertar_estoque_baixo',
            'intervalo_alerta_estoque_valor',
            'intervalo_alerta_estoque_unidade',
            'exigir_cliente_saida',
            'confirmar_saida_produto',
            'confirmar_saida_usuario',
            'tempo_inatividade_sessao',
            'registrar_historico_alteracoes',
        ]

        widgets = {
            # ESTOQUE
            'quantidade_minima_estoque': forms.NumberInput(attrs={
                'id': 'inputQuantidadeMinimaEstoque',
                'class': 'input-configuracao',
                'min': 0,
                'step': 1,
            }),
            'alertar_estoque_baixo': forms.CheckboxInput(attrs={
                'id': 'id_alertar_estoque_baixo',
            }),
            'intervalo_alerta_estoque_valor': forms.HiddenInput(attrs={
                'id': 'id_intervalo_alerta_estoque_valor',
            }),
            'intervalo_alerta_estoque_unidade': forms.HiddenInput(attrs={
                'id': 'id_intervalo_alerta_estoque_unidade',
            }),
            'exigir_cliente_saida': forms.CheckboxInput(attrs={
                'id': 'id_exigir_cliente_saida',
            }),
            'confirmar_saida_produto': forms.CheckboxInput(attrs={
                'id': 'id_confirmar_saida_produto_sistema',
            }),
            'confirmar_saida_usuario': forms.CheckboxInput(attrs={
                'id': 'id_confirmar_saida_usuario_sistema',
            }),

            # SEGURANÇA
            'tempo_inatividade_sessao': forms.NumberInput(attrs={
                'id': 'inputTempoInatividade',
                'class': 'input-configuracao',
                'min': 1,
                'max': 30,
                'step': 1,
            }),
            'registrar_historico_alteracoes': forms.CheckboxInput(attrs={
                'id': 'id_registrar_historico_alteracoes',
            }),
        }

    def clean_tempo_inatividade_sessao(self):
        valor = self.cleaned_data.get("tempo_inatividade_sessao")
        if valor is None or valor < 1 or valor > 30:
            raise forms.ValidationError("O tempo de inatividade deve ser entre 1 e 30 minutos.")
        return valor

    def clean(self):
        cleaned_data = super().clean()
        unidade = cleaned_data.get('intervalo_alerta_estoque_unidade')
        valor = cleaned_data.get('intervalo_alerta_estoque_valor')

        if unidade in self.LIMITES_INTERVALO and valor is not None:
            minimo, maximo = self.LIMITES_INTERVALO[unidade]
            if not (minimo <= valor <= maximo):
                self.add_error(
                    'intervalo_alerta_estoque_valor',
                    f'Para {unidade}, o valor deve estar entre {minimo} e {maximo}.'
                )

        return cleaned_data
"""
Copyright 2023-2025 National Technology & Engineering Solutions of Sandia, LLC (NTESS).
Under the terms of Contract DE-NA0003525 with NTESS, the U.S. Government retains certain rights in this software.

You should have received a copy of the BSD License along with HELPR.

Stub context for rendering hygu components outside a host app.

Components source all style tokens from the Globals.qml singleton, so no style context is
stubbed here — a component that regresses to a bare-identifier style lookup fails the smoke
test's zero-QML-warnings gate. Components still bind typed Python form fields, so this module
provides factories for live form-field instances for the gallery and the smoke test.
"""
import tempfile
from pathlib import Path

from ..config import get_config
from ..forms.fields import (BoolFormField, ChoiceFormField, IntFormField, NumFormField,
                            NumListFormField, StringFormField)
from ..forms.fields_probabilistic import UncertainFormField
from ..forms.results import ResultsForm
from ..models.fields import (BoolField, ChoiceField, IntField, NumField, NumListField,
                             StringField)
from ..models.fields_probabilistic import UncertainField
from ..models.models import ModelBase
from ..utils.distributions import BaseChoiceList, Distributions
from ..utils.units_of_measurement import Pressure


def ensure_config(base_dir=None):
    """Fill in the config values ModelBase needs, without clobbering a configured host."""
    cfg = get_config()
    if cfg.cwd_dir is None:
        cfg.cwd_dir = Path(base_dir) if base_dir else Path(tempfile.mkdtemp(prefix='hygu_gallery_'))
    if cfg.session_dir is None:
        cfg.session_dir = cfg.cwd_dir
    return cfg


# ==================== Form-field factories ====================
# Each returns a live form field; the backing model and field are appended to `keep`
# so they outlive the QML objects bound to them.

def num_field(keep, label='Distance to target', value=50.0, min_value=0, max_value=100,
              unit_type=Pressure, unit=Pressure.mpa):
    model = NumField(label=label, value=value, min_value=min_value, max_value=max_value,
                     unit_type=unit_type, unit=unit)
    field = NumFormField(param=model)
    keep.extend((model, field))
    return field


def int_field(keep, label='Sample count', value=50, min_value=1, max_value=10000):
    model = IntField(label=label, value=value, min_value=min_value, max_value=max_value)
    field = IntFormField(param=model)
    keep.extend((model, field))
    return field


def bool_field(keep, label='Enable feature', value=True):
    model = BoolField(label=label, value=value)
    field = BoolFormField(param=model)
    keep.extend((model, field))
    return field


def string_field(keep, label='Analysis name', value='Test analysis'):
    model = StringField(label=label, value=value)
    field = StringFormField(param=model)
    keep.extend((model, field))
    return field


def choice_field(keep, label='Study type',
                 choices=(('det', 'Deterministic'), ('prb', 'Probabilistic'), ('bnd', 'Bounds'))):
    choice_list = type('StubChoiceList', (BaseChoiceList,),
                       {'keys': [c[0] for c in choices], 'labels': [c[1] for c in choices]})
    model = ChoiceField(label=label, choices=choice_list, value=choice_list.keys[0])
    field = ChoiceFormField(param=model)
    keep.extend((model, field))
    return field


def num_list_field(keep, label='Cycle times', value=(1.0, 2.0, 3.0, 4.0, 5.0),
                   min_value=0, max_value=100):
    model = NumListField(label=label, value=list(value), min_value=min_value,
                         max_value=max_value, unit_type=Pressure, unit=Pressure.mpa)
    field = NumListFormField(param=model)
    keep.extend((model, field))
    return field


def uncertain_field(keep, label='Uncertain input', value=50.0, distr=Distributions.det, **kwargs):
    model = UncertainField(label=label, value=value, distr=distr,
                           min_value=kwargs.pop('min_value', 0),
                           max_value=kwargs.pop('max_value', 100),
                           unit_type=Pressure, unit=Pressure.mpa, **kwargs)
    field = UncertainFormField(param=model)
    keep.extend((model, field))
    return field


def results_form(keep, analysis_id=1):
    """A live ResultsForm (requires ensure_config() first)."""
    model = ModelBase()
    model.analysis_name.value = 'Demo analysis'
    form = ResultsForm(analysis_id, model)
    keep.append(form)
    return form


def gallery_fields(keep):
    """Context-property name -> form field for every state the gallery shows."""
    null_num = num_field(keep, label='Optional value')
    null_num.set_null('value')
    long_num = num_field(
        keep,
        label='A deliberately long parameter label that should wrap or elide instead of clipping',
        value=123456.789012)
    return {
        'g_num': num_field(keep),
        'g_num2': num_field(keep, label='Second value', value=25.0),
        'g_num_null': null_num,
        'g_num_long': long_num,
        'g_int': int_field(keep),
        'g_bool': bool_field(keep),
        'g_string': string_field(keep),
        'g_string_long': string_field(
            keep, label='Long text value',
            value='A long string value that should not clip or overflow its input ' * 3),
        'g_choice': choice_field(keep),
        'g_numlist': num_list_field(keep),
        'g_unc_det': uncertain_field(keep, label='Uncertain (deterministic)'),
        'g_unc_nor': uncertain_field(keep, label='Uncertain (normal)',
                                     distr=Distributions.nor, mean=50.0, std=10.0),
        'g_unc_log': uncertain_field(keep, label='Uncertain (lognormal)',
                                     distr=Distributions.log, mu=3.9, sigma=0.2),
        'g_readonly': uncertain_field(keep, label='Computed result', value=123.456),
        'g_file': string_field(keep, label='Input file', value='/path/to/data.csv'),
        'g_dir': string_field(keep, label='Output directory', value='/path/to/output'),
        'g_queue_fm': results_form(keep),
    }

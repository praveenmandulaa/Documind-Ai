from core import chunks, extract, prompt
import pytest

def test_chunks(): assert list(chunks('a b c d e',3,1))==['a b c','c d e']
def test_empty(): assert list(chunks(''))==[]
def test_invalid():
    with pytest.raises(ValueError): list(chunks('a',2,2))
def test_text(): assert extract('a.txt',b'hello')==[(None,'hello')]
def test_unsupported():
    with pytest.raises(ValueError): extract('a.exe',b'hello')
def test_prompt(): assert '[1] evidence' in prompt('why',[{'content':'evidence'}])

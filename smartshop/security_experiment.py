# Exclusivement pour les tests d'analyse statique ; ne jamais déployer ce fichier.
import os
import pickle


def example_eval():
    return eval("1 + 2")


def example_exec():
    exec("result = 1 + 2")


def example_os_system():
    return os.system("echo static-analysis-example")


def example_pickle_loads():
    return pickle.loads(b"N.")


def example_api_key():
    api_key = "fake-example-key"
    return api_key

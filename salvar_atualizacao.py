#!/usr/bin/env python3
"""Salva a atualização sem force-push e sem sobrescrever estado remoto novo."""
import os
import subprocess
import sys
import time


def run(*args, check=True):
    return subprocess.run(args, check=check)


def output(*args):
    return subprocess.check_output(args, text=True).strip()


def commit_data():
    run('git', 'add', '--', 'data')
    if run('git', 'diff', '--cached', '--quiet', check=False).returncode:
        run('git', 'commit', '-m', 'Atualização PhizTV: catálogo, reprodução e estado')


def main():
    branch = os.environ.get('BRANCH_NAME') or output('git', 'branch', '--show-current')
    if not branch:
        raise RuntimeError('Branch não identificada; configure BRANCH_NAME no workflow')
    run('git', 'check-ref-format', '--branch', branch)
    remote = 'refs/remotes/origin/' + branch
    run('git', 'config', 'user.name', 'github-actions[bot]')
    run('git', 'config', 'user.email', '41898282+github-actions[bot]@users.noreply.github.com')
    # Apenas data/ pode estar alterada pelo coletor. Não descartar edições alheias.
    changed = subprocess.check_output(['git', 'status', '--porcelain', '--untracked-files=all'], text=True)
    for line in changed.splitlines():
        path = line[3:]
        if not path.startswith('data/'):
            raise RuntimeError('Há alterações fora de data/. Salve-as antes de continuar: ' + path)
    baseline = output('git', 'rev-parse', 'HEAD')
    commit_data()
    for attempt in range(1, 5):
        print('Tentativa de sincronização %s/4' % attempt, flush=True)
        run('git', 'fetch', 'origin', '+refs/heads/' + branch + ':' + remote)
        # Se o remoto já é ancestral do commit gerado, podemos enviar diretamente.
        ahead = run('git', 'merge-base', '--is-ancestor', remote, 'HEAD', check=False)
        if ahead.returncode not in (0, 1):
            raise RuntimeError('Não foi possível comparar o histórico remoto')
        if ahead.returncode == 1:
            differences = run('git', 'diff', '--quiet', baseline, remote, '--', 'data', check=False)
            if differences.returncode not in (0, 1):
                raise RuntimeError('Não foi possível comparar o estado dos canais')
            if differences.returncode == 0:
                # O remoto mudou apenas fora dos arquivos gerados. Reaplicar nosso
                # commit preserva tanto essas edições quanto a coleta atual.
                print('Mudanças externas ao estado: integrando o histórico.', flush=True)
                rebased = run('git', 'rebase', remote, check=False)
                if rebased.returncode:
                    run('git', 'rebase', '--abort', check=False)
                    raise RuntimeError('Conflito ao integrar o histórico. Nenhum push forçado foi realizado.')
                baseline = output('git', 'rev-parse', remote)
            else:
                # O commit local contém apenas saídas reproduzíveis em data/.
                # Não escolher ours/theirs para o JSON de contadores: refazer a
                # rodada em cima do estado remoto é a única opção conservadora.
                print('Estado remoto atualizado: refazendo coleta sobre o estado mais recente.', flush=True)
                run('git', 'reset', '--hard', remote)
                baseline = output('git', 'rev-parse', 'HEAD')
                run(sys.executable, '-m', 'pip', 'install', '-r', 'requirements.txt')
                run(sys.executable, '-m', 'unittest', 'discover', '-s', 'tests', '-v')
                run(sys.executable, 'gerar_m3u.py', '--saida', 'data', '--workers', '4', '--segundos', '8')
                commit_data()
        pushed = run('git', 'push', 'origin', 'HEAD:refs/heads/' + branch, check=False)
        if pushed.returncode == 0:
            print('Lista e estado sincronizados com sucesso.', flush=True)
            return 0
        if attempt < 4:
            print('Envio recusado; buscando novamente antes de tentar.', flush=True)
            time.sleep(3)
    raise RuntimeError('Não foi possível enviar após quatro tentativas. Confira concorrência e permissões; não houve force-push.')


if __name__ == '__main__':
    sys.exit(main())

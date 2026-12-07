import os
import shutil

SHEET = 'keyframes.jpg'


def main():
    here = os.path.dirname(os.path.abspath(__file__))
    out_dir = os.environ.get('MAKEFUN_OUTPUT_DIR', '/output')
    os.makedirs(out_dir, exist_ok=True)
    out = os.path.join(out_dir, 'entry.png')
    shutil.copyfile(os.path.join(here, SHEET), out)
    print(out)


if __name__ == '__main__':
    main()

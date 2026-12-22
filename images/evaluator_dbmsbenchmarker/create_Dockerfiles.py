import glob
import os
import shutil
import subprocess
import argparse
import sys

#versions = ['v0.12.1','v0.12.2','v0.12.3','v0.12.4','v0.12.5']
#versions = ['v0.14.2','v0.14.1','v0.14.0','dev']
#versions = ['v0.14.16']

description = """Create Dockerfiles for DBMSBenchmarker images in bexhoma - evaluator"""

#: The repository this folder belongs to: its notebooks and its bexhoma go into the image.
REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))


def stage_build_context():
	"""Copy the collector notebooks and a bexhoma wheel of this repository into the build context.

	The build context is this folder, which holds neither; both are taken from the
	working tree, so the image gets the notebooks and the code of the version built.
	./notebooks and ./wheels are git-ignored and replaced on every build.
	"""
	for folder in ('notebooks', 'wheels'):
		shutil.rmtree(folder, ignore_errors=True)
		os.makedirs(folder)
	notebooks = os.path.join(REPO, 'notebooks')
	for filename in glob.glob(os.path.join(notebooks, '*.ipynb')) + [os.path.join(notebooks, 'notebookutils.py')]:
		shutil.copy(filename, 'notebooks')
	returncode = subprocess.call([sys.executable, '-m', 'pip', 'wheel', '--no-deps', '--wheel-dir', 'wheels', REPO])
	if returncode != 0:
		sys.exit(returncode)


parser = argparse.ArgumentParser(description=description)
parser.add_argument('-v', '--version', help='which version of DBMSBenchmarker to use', default='v0.14.16')
parser.add_argument('-i', '--image-tag', help='tag of the image to be created', default='v0.14.16')
args = parser.parse_args()

versions = [args.version]
image_versions = [args.image_tag]

stage_build_context()

with open('Dockerfile_template', 'r') as file:
	dockerfile = file.read()

print(dockerfile)

for version in versions:
	print(version)
	filename_versioned = 'Dockerfile_{}'.format(version)
	with open(filename_versioned, 'w', newline='\n') as file:
		file.write(dockerfile.format(version=version, DBMSBENCHMARKER_CONNECTION="{DBMSBENCHMARKER_CONNECTION}"))
	#subprocess.call(['docker', 'build', '-f', filename_versioned, '--no-cache', '-t', 'bexhoma/evaluator_dbmsbenchmarker:'+args.image_tag, '.'])
	returncode = subprocess.call(['docker', 'build', '-f', filename_versioned, '-t', 'bexhoma/evaluator_dbmsbenchmarker:'+args.image_tag, '.'])
	if returncode != 0:
		sys.exit(returncode)

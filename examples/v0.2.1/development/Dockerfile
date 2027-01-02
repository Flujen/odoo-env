FROM odoo:19.0
USER root
# Packages of the system that a module needs go here, with apt-get
COPY requirements.txt /tmp/requirements.txt
RUN pip3 install --no-cache-dir --break-system-packages -r /tmp/requirements.txt
USER odoo

# make gives the exact image instead
ARG ODOO_IMAGE=odoo:19.0
FROM ${ODOO_IMAGE}
USER root
# Packages of the system that a module needs go here, with apt-get
COPY requirements.txt /tmp/requirements.txt
RUN pip3 install --no-cache-dir --break-system-packages -r /tmp/requirements.txt
# The code goes inside, from repos/. Odoo can read it and not change it, whatever the permissions
# that it has in the server
COPY odoo.conf /etc/odoo/odoo.conf
COPY . /mnt/repos
RUN chmod -R u=rwX,go=rX /etc/odoo/odoo.conf /mnt/repos
USER odoo

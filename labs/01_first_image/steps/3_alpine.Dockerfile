# Still Apache, but on Alpine Linux instead of Ubuntu.
FROM httpd:2.4.72-alpine@sha256:5f1037c652aeef1cba075073b478cccb3427c3926acf939f838f3eba33425b34
COPY index.html /usr/local/apache2/htdocs/index.html

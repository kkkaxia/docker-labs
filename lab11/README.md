`echo "<html><body><h1>Laboratorium 11</h1><p>Laboratorium 11 - Kateryna Zinchuk - web1 </p></body></html>" > web1/index.html`

`echo "<html><body><h1>Laboratorium 11</h1><p>Laboratorium 11 - Kateryna Zinchuk - web2 </p></body></html>" > web2/index.html`

`echo "<html><body><h1>Laboratorium 11</h1><p>Laboratorium 11 - Kateryna Zinchuk - web3 </p></body></html>" > web3/index.html`


`docker network create --driver bridge lab11net`

```bash
docker run -d `
  --name web1 `
  --network lab11net `
  -p 8081:80 `
  --mount type=bind,source=~\Desktop\lab11\web1,target=/usr/share/nginx/html,readonly `
  --mount type=bind,source=~\Desktop\lab11\logs\web1,target=/var/log/nginx `
  nginx:latest

```docker run -d `
  --name web2 `
  --network lab11net `
  -p 8082:80 `
  --mount type=bind,source=~\Desktop\lab11\web2,target=/usr/share/nginx/html,readonly `
  --mount type=bind,source=~\Desktop\lab11\logs\web2,target=/var/log/nginx `
  nginx:latest 

```docker run -d `
  --name web3 `
  --network lab11net `
  -p 8083:80 `
  --mount type=bind,source=~\Desktop\lab11\web3,target=/usr/share/nginx/html,readonly `
  --mount type=bind,source=~\Desktop\lab11\logs\web3,target=/var/log/nginx `
  nginx:latest 

`Get-Content ~\Desktop\lab11\logs\web1\access.log`

`Get-Content ~\Desktop\lab11\logs\web2\access.log`

`Get-Content ~\Desktop\lab11\logs\web3\access.log`

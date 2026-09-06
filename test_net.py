import speedtest

st = speedtest.Speedtest()

print("Buscando el mejor servidor...")
st.get_best_server()

print("Midiendo velocidad de descarga...")
download = st.download()

print("Midiendo velocidad de subida...")
upload = st.upload()

# Convertir de bits/s a Mbps
download_mbps = download / 1_000_000
upload_mbps = upload / 1_000_000

print("\n--- RESULTADO ---")
print(f"Descarga: {download_mbps:.2f} Mbps")
print(f"Subida:   {upload_mbps:.2f} Mbps")
print(f"Ping:     {st.results.ping:.2f} ms")

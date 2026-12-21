// The 20 places CUAYO monitors (active rows of dbt/seeds/locations.csv), for the top-bar
// search. tests/test_dashboard_places.py keeps this list in sync with the seed.
export const PLACES = [
	{
		"city": "Kota Adm. Jakarta Pusat",
		"location": "Menteng",
		"label": "Jakarta Pusat",
		"jabodetabek": true
	},
	{
		"city": "Kota Adm. Jakarta Utara",
		"location": "Penjaringan",
		"label": "Jakarta Utara",
		"jabodetabek": true
	},
	{
		"city": "Kota Adm. Jakarta Barat",
		"location": "Kebon Jeruk",
		"label": "Jakarta Barat",
		"jabodetabek": true
	},
	{
		"city": "Kota Adm. Jakarta Selatan",
		"location": "Melawai",
		"label": "Jakarta Selatan",
		"jabodetabek": true
	},
	{
		"city": "Kota Adm. Jakarta Timur",
		"location": "Duren Sawit",
		"label": "Jakarta Timur",
		"jabodetabek": true
	},
	{
		"city": "Kabupaten Bogor",
		"location": "Pondok Rajeg",
		"label": "Kab. Bogor",
		"jabodetabek": true
	},
	{
		"city": "Kabupaten Bekasi",
		"location": "Cikarangkota",
		"label": "Kab. Bekasi",
		"jabodetabek": true
	},
	{
		"city": "Kota Bogor",
		"location": "Gudang",
		"label": "Bogor",
		"jabodetabek": true
	},
	{
		"city": "Kota Bekasi",
		"location": "Pekayonjaya",
		"label": "Bekasi",
		"jabodetabek": true
	},
	{
		"city": "Kota Depok",
		"location": "Kemiri Muka",
		"label": "Depok",
		"jabodetabek": true
	},
	{
		"city": "Kota Tangerang",
		"location": "Sukarasa",
		"label": "Tangerang",
		"jabodetabek": true
	},
	{
		"city": "Kota Tangerang Selatan",
		"location": "Ciater",
		"label": "Tangerang Selatan",
		"jabodetabek": true
	},
	{
		"city": "Kota Medan",
		"location": "Pasar Baru",
		"label": "Medan",
		"jabodetabek": false
	},
	{
		"city": "Kota Palembang",
		"location": "Tiga-puluh-lima Ilir",
		"label": "Palembang",
		"jabodetabek": false
	},
	{
		"city": "Kota Bandung",
		"location": "Braga",
		"label": "Bandung",
		"jabodetabek": false
	},
	{
		"city": "Kota Semarang",
		"location": "Miroto",
		"label": "Semarang",
		"jabodetabek": false
	},
	{
		"city": "Kota Yogyakarta",
		"location": "Kricak",
		"label": "Yogyakarta",
		"jabodetabek": false
	},
	{
		"city": "Kota Surabaya",
		"location": "Embong Kaliasin",
		"label": "Surabaya",
		"jabodetabek": false
	},
	{
		"city": "Kota Denpasar",
		"location": "Dangin Puri Kelod",
		"label": "Denpasar",
		"jabodetabek": false
	},
	{
		"city": "Kota Makassar",
		"location": "Bontorannu",
		"label": "Makassar",
		"jabodetabek": false
	}
];

export const DEFAULT_CITY = 'Kota Adm. Jakarta Pusat';

export const shortCity = (c = '') =>
	c.startsWith('Kota Adm. ') ? c.slice(10) : c.startsWith('Kabupaten ') ? 'Kab. ' + c.slice(10) : c.startsWith('Kota ') ? c.slice(5) : c;

"""Fictional demo records. No phone numbers or websites; never verified."""
ROWS = [
 ("truck","Brahmaputra Demo Carriers","Guwahati","Assam","Truck"),
 ("truck","Kamrup Sample Trailers","Guwahati","Assam","Trailer"),
 ("truck","Barak Valley Test Transport","Silchar","Assam","Container Truck"),
 ("truck","Upper Assam Mock Haulage","Dibrugarh","Assam","Heavy Vehicle"),
 ("truck","Khasi Hills Demo Movers","Shillong","Meghalaya","Truck"),
 ("truck","Imphal Sample Roadlines","Imphal","Manipur","Truck"),
 ("truck","Dimapur Test Logistics","Dimapur","Nagaland","Trailer"),
 ("truck","Agartala Mock Freight","Agartala","Tripura","Container Truck"),
 ("rail","New Guwahati Demo Rail Cargo","Guwahati","Assam","Rail Freight"),
 ("rail","Tinsukia Sample Containers","Tinsukia","Assam","Container Transportation"),
 ("rail","Jorhat Test Cargo Handlers","Jorhat","Assam","Cargo Handling"),
 ("rail","Itanagar Mock Forwarders","Itanagar","Arunachal Pradesh","Freight Forwarding"),
 ("rail","Aizawl Demo Freight Links","Aizawl","Mizoram","Freight Forwarding"),
 ("rail","Gangtok Sample Rail Services","Gangtok","Sikkim","Rail Freight"),
]

def sample_records():
    for i, (cat, company, city, state, kind) in enumerate(ROWS, 1):
        yield dict(category=cat, company=f"[SAMPLE] {company}", name=f"Sample Contact {i}", city=city,
                   state=state, email=f"sample{i}@example.com", is_sample=True,
                   source_url="sample://demo-data", status="Invalid" if i == 14 else "Pending",
                   **{"vehicle_type" if cat == "truck" else "service_type": kind})

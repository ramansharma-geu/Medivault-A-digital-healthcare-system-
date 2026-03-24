USE MediVault;
-- Insert sample records (MySQL)
INSERT INTO Pharmacy (name,address,email,phone) VALUES ('Main Pharmacy','123 Street','pharm@x.com','9999999999');
INSERT INTO Medicine (name,type,description,stock_qty,threshold_qty,pharmacy_id) VALUES ('Paracetamol','Tablet','Pain killer',100,10,1);

Use the official Python image.
FROM python:3.9-slim

Set environment variables
ENV PYTHONDONTWRITEBYTECODE 1
ENV PYTHONUNBUFFERED 1

Set the working directory in the container
WORKDIR /app

Install dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

Copy the project code into the container
COPY . .

Expose the port Gunicorn will run on
EXPOSE 8080

Command to run the application using Gunicorn
Cloud Run sets the PORT environment variable automatically
CMD ["gunicorn", "--bind", "0.0.0.0:8080", "--workers", "2", "neurovana_project.wsgi"]
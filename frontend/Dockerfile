# Stage 1: Build the React application
# Use a specific version of Node for consistency
FROM node:20-alpine AS builder

# Set the working directory in the container
WORKDIR /app

# Copy package.json and yarn.lock to leverage Docker cache
# This step only re-runs if these files change
COPY package.json yarn.lock ./

# Install dependencies cleanly inside the container using Yarn
RUN yarn install

# Copy the rest of the application source code
COPY . .

# Build the application for production using Yarn
RUN yarn build

# Stage 2: Serve the application with Nginx
# Use a lightweight and secure Nginx image
FROM nginx:stable-alpine

# Copy the built static files from the builder stage to the Nginx server directory
COPY --from=builder /app/dist /usr/share/nginx/html

# Copy the custom Nginx configuration
COPY nginx.conf /etc/nginx/conf.d/default.conf

# Tell Docker that the container listens on port 80
EXPOSE 80

# The command to run when the container starts
CMD ["nginx", "-g", "daemon off;"]